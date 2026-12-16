"""One restricted clock for historical timing, synthetic buffs and casts.

Research only. Fixed stationary target, no crit, death, moving targets,
overlapping autos, launch hooks or unsupported status sources. Attack cadence
snapshotted at start, AD at launch, passive/active AP at impact. Expiry before
pulse before other same-time events (otherwise FIFO). These are hypotheses.
"""
from dataclasses import replace
from fractions import Fraction as F
from heapq import heappush, heappop
from itertools import count
from math import isclose
import json
import sys
from engine import effects
from engine.combat import DamageType, EventKind
from engine.loader import load_all
from engine.items import ItemRegistry, ItemError
from engine.schema import ItemDef
from explicit_clock_adapter import build
from dynamic_clock_slice import ITEM
from champion_timing_reference import historical, simulate
from coverage_guard import Assessment
from research_optimizer import research_search
from loadout_search import loadouts

ABILITY="research_unified_clock_ability"
MANA="research_unified_mana"

@effects.register(MANA,effects.EffectTrigger.ON_ATTACK)
def mana(ctx):
    ctx.sim.grant_mana(ctx.source,5,reason="research_extra_mana")

@effects.register(ABILITY,effects.EffectTrigger.ON_ATTACK)
def passive(ctx):
    clock=ctx.sim.research_clock
    ctx.sim.deal_damage(ctx.source,ctx.target,float(clock.s.passive)*ctx.source.derived_stats().ability_power/100,
        DamageType.MAGIC,source_label="research_passive",can_crit=False,trigger_effects=False)

@effects.register(ABILITY)
def cast(ctx):
    ctx.sim.research_clock.commit_spell()

def q(value):
    # Project only values representable at the declared rational resolution.
    # Native float32 and legacy binary64 can differ by several ulps.
    result=F(float(value)).limit_denominator(100000)
    assert isclose(float(result),float(value),rel_tol=1e-6,abs_tol=1e-7)
    return result

def items(unique=False):
    return {"pulse":ItemDef(id=ITEM,display_name="Synthetic pulse",is_component=False,
                 category="advanced",effect_id=ITEM,unique=unique),
            "mana":ItemDef(id=MANA,display_name="Synthetic mana",is_component=False,
                 category="advanced",effect_id=MANA)}

class Unified:
    projectile_mode=False  # opt-in research hypothesis; preserve legacy regression path
    stochastic_mode=False
    def __init__(self,data,s,pulses=(),lifetime=F(1,2),ids=(),unique=False,seed=11):
        if lifetime<=0 or any(t<0 for t in pulses):
            raise ValueError("invalid pulse schedule")
        self.s,self.lifetime=s,lifetime
        self.now=self.locked_until=F(0)
        self.queue,self.sequence,self.owned=[],count(),[]
        self.trace=[]
        defs=items(unique)
        b=build(data,s,F(0),equipped=tuple(defs[i] for i in ids),ability_id=ABILITY,seed=seed)
        self.sim,self.actor,self.target=b.sim,b.actor,b.target
        self.sim.research_clock=self
        # No stochastic behavior admitted here; forward the seed anyway.
        self.seed=seed
        self.schedule(F(0),"decide")
        for t in pulses:
            self.schedule(t,"pulse")

    def schedule(self,t,kind,payload=None):
        assert t>=self.now
        priority={"expire":0,"pulse":1,"regen":1}.get(kind,2)
        if self.projectile_mode and kind in ("ready","decide"):
            priority=3
        heappush(self.queue,(t,priority,next(self.sequence),kind,payload))

    def note(self,k,d=0,r=None):
        self.trace.append((self.now,k,q(d),r))

    def expire(self):
        assert {id(s) for s in self.actor.status_effects}=={id(s) for s,_ in self.owned}
        for s,end in self.owned:
            s.remaining=float(max(F(0),end-self.now))
        self.actor.tick_statuses(0)
        self.owned=[(s,end) for s,end in self.owned if end>self.now]
        assert {id(s) for s in self.actor.status_effects}=={id(s) for s,_ in self.owned}

    def ready(self):
        return self.actor.current_mana>=self.s.mana_cost and self.now>=self.locked_until

    def commit_spell(self):
        # Allocate at admission, not impact time: overlapping casts retain identity.
        self.cast_serial=getattr(self,"cast_serial",0)+1
        self.note("cast_start",r=q(self.actor.current_mana))
        self.locked_until=self.now+self.s.mana_lock
        self.actor.mana_locked_until=float(self.locked_until)
        self.schedule(self.now+min(F(".3183"),self.s.cast_effect_delay),"cast_spawn")
        self.schedule(self.now+self.s.cast_effect_delay,"cast_hit",self.cast_serial)
        self.schedule(self.now+self.s.cast_action,"decide")

    def cast_impact(self, damage, cast_id):
        self.sim.deal_damage(self.actor,self.target,damage,DamageType.MAGIC,
            source_label="research_cast",can_crit=False,trigger_effects=False)

    def run(self):
        while self.queue and self.queue[0][0]<=self.s.duration:
            self.now,_,_,kind,payload=heappop(self.queue)
            self.sim.t=float(self.now)
            self.sim.tick_index+=1
            self.expire()
            assert self.actor.alive and self.target.alive
            if kind=="expire":
                continue
            if kind=="pulse":
                self.sim._fire_item_triggers(self.actor,effects.EffectTrigger.PERIODIC)
            elif kind=="regen":
                amount=self.actor.derived_stats().mana_regen/4
                gained=self.sim.grant_mana(self.actor,amount,reason="research_regen")
                if amount:
                    self.note("regen_gain" if gained else "regen_blocked",r=q(self.actor.current_mana))
            elif kind=="decide":
                if self.ready():
                    assert self.sim._try_cast(self.actor,self.target)
                else:
                    speed=q(self.actor.derived_stats().attack_speed)
                    if self.projectile_mode:
                        # Explicit precision of this research stat domain.
                        speed=F(str(round(float(speed),6)))
                    period=1/speed
                    windup=self.s.windup*period/self.s.period
                    if not self.projectile_mode and windup+self.s.flight+self.s.recovery>period:
                        raise ValueError("overlapping attack cycle outside scope")
                    self.note("attack_start")
                    self.note("speed",speed)
                    if self.projectile_mode:
                        # Model actor recovery separately from projectile flight.
                        # Base .60s = original .17 flight + .43 post-impact recovery.
                        # Scale this actor phase with attack speed; not game verified.
                        recovery=(self.s.flight+self.s.recovery)*period/self.s.period
                        if windup+recovery>period:
                            raise ValueError("actor phase exceeds cycle")
                        self.schedule(self.now+windup,"launch",(self.now+period,recovery))
                    else:
                        self.schedule(self.now+windup,"launch",self.now+period)
            elif kind=="launch":
                ad=self.actor.derived_stats().attack_damage
                self.note("launch")
                self.note("launch_ad",ad)
                if self.projectile_mode:
                    next_start,recovery=payload
                    count_before=len(self.sim.projectiles)
                    # Native ranged launch produces the actual Projectile and snapshots AD.
                    self.sim._auto_attack(self.actor,self.target)
                    assert len(self.sim.projectiles)==count_before+1
                    projectile=self.sim.projectiles[-1]
                    if self.stochastic_mode:
                        assert isclose(projectile.raw_damage,ad*(self.actor.derived_stats().crit_damage if projectile.is_crit else 1))
                        ad=projectile.raw_damage
                    else:
                        assert not projectile.is_crit and isclose(projectile.raw_damage,ad)
                    assert projectile.source_uid==self.actor.uid and projectile.target_uid==self.target.uid
                    deadline=self.now+self.s.flight
                    self.flight_deadlines[id(projectile)]=deadline
                    projectile.remaining=float(self.s.flight)
                    self.max_in_flight=max(self.max_in_flight,len(self.sim.projectiles))
                    self.schedule(deadline,"hit",(projectile,ad))
                    self.schedule(self.now+recovery,"ready",next_start)
                else:
                    self.schedule(self.now+self.s.flight,"hit",(payload,ad))
            elif kind=="hit":
                next_start,ad=payload
                before=self.target.current_hp
                ap=self.actor.derived_stats().ability_power
                if getattr(self,"conditional_mode",False):
                    attack_amp=(1+self.actor.derived_stats().damage_amp)*self.sim._damage_multiplier_from_items(self.actor,self.target)
                if self.projectile_mode:
                    projectile=next_start
                    assert self.flight_deadlines.get(id(projectile))==self.now
                    assert any(p is projectile for p in self.sim.projectiles)
                    # Project the exact deadlines at the native ticker seam.
                    for p in self.sim.projectiles:
                        p.remaining=float(self.flight_deadlines[id(p)]-self.now)
                    assert sum(p.remaining<=0 for p in self.sim.projectiles)==1
                    self.sim._advance_projectiles(0)
                    assert not any(p is projectile for p in self.sim.projectiles)
                    del self.flight_deadlines[id(projectile)]
                else:
                    self.sim._land_attack(self.actor,self.target,ad,DamageType.PHYSICAL,False)
                if getattr(self,"conditional_mode",False):
                    # Native ON_ATTACK item grants precede the ability rider.
                    ap=self.actor.derived_stats().ability_power
                passive_damage=float(self.s.passive)*ap/100
                expected_loss=(ad*self.sim.mitigation_multiplier(self.target,DamageType.PHYSICAL)
                    +passive_damage*self.sim.mitigation_multiplier(self.target,DamageType.MAGIC))
                # Static outgoing damage amplification is part of both packets.
                expected_loss*=1+self.actor.derived_stats().damage_amp
                if getattr(self,"conditional_mode",False):
                    expected_loss=ad*self.sim.mitigation_multiplier(self.target,DamageType.PHYSICAL)*attack_amp + passive_damage*self.sim.mitigation_multiplier(self.target,DamageType.MAGIC)*(1+self.actor.derived_stats().damage_amp)
                assert isclose(before-self.target.current_hp,expected_loss,abs_tol=1e-5)
                self.note("attack_hit",ad)
                self.note("passive_hit",passive_damage)
                self.note("mana_gain" if self.now>=self.locked_until else "mana_blocked",
                          r=q(self.actor.current_mana))
                if not self.projectile_mode:
                    self.schedule(self.now+self.s.recovery,"ready",next_start)
            elif kind=="ready":
                self.note("attack_ready")
                self.schedule(self.now if self.ready() else payload,"decide")
            elif kind=="cast_spawn":
                self.note("cast_spawn")
            elif kind=="cast_hit":
                damage=float(self.s.active)*self.actor.derived_stats().ability_power/100
                self.cast_impact(damage,payload)
                self.note("cast_hit",damage)
            else:
                raise AssertionError(kind)
        self.now=self.s.duration
        self.sim.t=float(self.now)
        self.expire()
        return self.trace

def oracle(s,pulses,lifetime,ids):
    """Independent interval-count model, not an event scheduler."""
    def n(t):
        return ids.count("pulse")*sum(p<=t<p+lifetime for p in pulses)
    now=lock=F(0)
    resource=s.starting_mana
    trace=[]
    def emit(t,k,d=0,r=None):
        if t<=s.duration:
            trace.append((t,k,F(d),r))
    while now<=s.duration:
        if now>=lock and resource>=s.mana_cost:
            resource-=s.mana_cost
            emit(now,"cast_start",r=resource)
            hit=now+s.cast_effect_delay
            emit(hit,"cast_hit",s.active*(1+F(n(hit),2)))
            lock=now+s.mana_lock
            now+=s.cast_action
            continue
        start=now
        speed=1/s.period+F(n(start),2)
        period=1/speed
        launch=start+s.windup*period/s.period
        hit=launch+s.flight
        ready=hit+s.recovery
        if ready>start+period:
            raise ValueError("overlap")
        emit(start,"attack_start")
        emit(start,"speed",speed)
        emit(launch,"launch")
        ad=s.ad*(1+F(n(launch),2))
        emit(launch,"launch_ad",ad)
        if hit>s.duration:
            break
        emit(hit,"attack_hit",ad)
        emit(hit,"passive_hit",s.passive*(1+F(n(hit),2)))
        if hit>=lock:
            resource+=s.mana_per_hit+5*ids.count("mana")
        emit(hit,"mana_gain" if hit>=lock else "mana_blocked",r=resource)
        emit(ready,"attack_ready")
        now=ready if ready>=lock and resource>=s.mana_cost else start+period
    return trace

def common(trace):
    return sorted((t,k,F(d),r) for t,k,d,r in trace if k not in ("cast_spawn","speed","launch_ad"))

def verify(data,s,pulses=(),lifetime=F(1,2),ids=(),unique=False,seed=11):
    clock=Unified(data,s,pulses,lifetime,ids,unique,seed)
    try:
        actual=clock.run()
        expected=oracle(s,pulses,lifetime,ids)
        assert sorted(e for e in actual if e[1]!="cast_spawn")==sorted(expected)
        damage=sum(d for _,k,d,_ in expected if k in ("attack_hit","passive_hit","cast_hit"))
        actor,target,sim=clock.actor,clock.target,clock.sim
        assert isclose(sim.damage_dealt.get(actor.uid,0),float(damage),abs_tol=1e-5)
        assert isclose(1e6-target.current_hp,float(damage),abs_tol=1e-5)
        logs=[e for e in sim.log.events if e.actor==actor.uid]
        for kind,via in (("attack_hit","auto"),("passive_hit","research_passive"),("cast_hit","research_cast")):
            got=[(e.t,e.detail["hp_lost"]) for e in logs if e.kind==EventKind.DAMAGE and e.detail["via"]==via]
            want=[(round(float(t),4),round(float(d),3)) for t,k,d,r in sorted(expected) if k==kind]
            assert got==want,(kind,got,want)
        assert [e.t for e in logs if e.kind==EventKind.CAST]==[round(float(t),4) for t,k,d,r in sorted(expected) if k=="cast_start"]
        assert not any(e.kind==EventKind.CAST_SKIPPED for e in logs)
        # Last grant total at each hit must match the oracle's final ledger value.
        mana_log={e.t:e.detail["total"] for e in logs if e.kind==EventKind.MANA}
        expected_mana={round(float(t),4):float(r) for t,k,d,r in expected if k=="mana_gain"}
        assert mana_log==expected_mana,(mana_log,expected_mana)
        assert sim.damage_dealt.get(target.uid,0)==0
        assert len(actor.status_effects)==ids.count("pulse")*sum(p<=s.duration<p+lifetime for p in pulses)
        if not ids:
            old,_=simulate(s)
            assert common(actual)==common(old)
        return {"damage":float(damage),"dps":float(damage/s.duration),
                "hits":sum(k=="attack_hit" for _,k,_,_ in expected),
                "casts":sum(k=="cast_start" for _,k,_,_ in expected),
                "impacts":sum(k=="cast_hit" for _,k,_,_ in expected)}
    finally:
        clock.sim._dispose_native_levels()

def main(path):
    data=load_all(path)
    s=historical()
    first=F(47,7)
    impact=first+s.cast_effect_delay
    fixed_cases=[s,historical(20),historical(30),replace(s,passive=F(50)),replace(s,recovery=F(0)),
      replace(s,duration=F(".5")),replace(s,duration=first),replace(s,duration=impact-F(1,10000)),
      replace(s,duration=impact),replace(s,cast_effect_delay=F(3)),replace(s,starting_mana=48,mana_lock=F(3)),
      replace(s,period=F(1),windup=F(".28"),recovery=F(".3"),cast_action=F(".56"),mana_lock=F(".56")),
      replace(s,flight=F(".34")),replace(s,cast_effect_delay=F(0))]
    fixed=[verify(data,sc) for sc in fixed_cases]
    # Re-run dynamic audit's eight cases with casting disabled by cost.
    dynamic_cases=[(F(4),(F(1,4),F(1),F(5,4),F(2)),F(1,2),0),
      (F(4),(F(1,4),F(1),F(5,4),F(2)),F(1,2),1),
      (F(1,2),(F(1,4),),F(1,4),1),(F(4999,10000),(F(1,4),),F(1,4),1),
      (F(4),(F(0),F(1),F(2)),F(1,2),2),(F(4),(F(0),F(1,2),F(1),F(3,2)),F(1,2),1),
      (F(1),(F(0),),F(1,6),1),(F(3,4),(F(1,4),),F(1,2),1)]
    dyn=[]
    for duration,pulses,life,copies in dynamic_cases:
        sc=replace(s,duration=duration,period=F(1),windup=F(1,4),flight=F(1,4),
             recovery=F(0),ad=F(100),passive=F(40),mana_cost=1000000)
        dyn.append(verify(data,sc,pulses,life,("pulse",)*copies))
    assert [r["damage"] for r in dyn]==[560,880,190,0,920,910,140,210]
    # Historical champion numbers and explicit synthetic items, NOT TFT items.
    # Unique pulse keeps every candidate inside the non-overlapping timing domain.
    defs=items(True)
    registry=ItemRegistry({**data.items,**{i.id:i for i in defs.values()}},data.config.max_items_per_unit)
    def legal(ids):
        try:
            registry.validate_loadout(tuple(defs[i].id for i in ids))
        except ItemError:
            return False
        return True
    pulses=tuple(F(i) for i in range(1,10))
    life=F(1,2)
    calls=[]
    def evaluate(ids,seed):
        calls.append((ids,seed))
        return verify(data,s,pulses,life,ids,True,seed)["dps"]
    assessments={i:Assessment("VERIFIED","synthetic contract only") for i in defs}
    args=dict(catalog=tuple(defs),slots=3,fixed=(),legal=legal,assessments=assessments,
        scenario=Assessment("VERIFIED","historical hypothesis and synthetic effects only"),
        seeds=(11,),evaluate=evaluate,selected=("mana",),verified_build=True,complete_catalog=True)
    out=research_search(**args)
    assert out["status"]=="RESEARCH_SAMPLE_ONLY" and not out["product_release_allowed"]
    assert len(out["ranking"])==2 and len(calls)==3
    # Exhaustive 0-3 slot comparison over exactly the same synthetic scope.
    rows=[]
    for slots in range(4):
        for ids in loadouts(tuple(defs),slots,(),legal):
            rows.append({"ids":ids,**verify(data,s,pulses,life,ids,True)})
    assert len(rows)==7 and any(r["casts"]>1 for r in rows)
    upto=research_search(**{**args,'at_most':True})
    assert upto['status']=='RESEARCH_SAMPLE_ONLY' and len(upto['ranking'])==7
    assert upto['ranking'][0][0]==('mana','pulse') and upto['ranking'][0][1]>out['ranking'][0][1]
    assert upto['ranking'][0][1]==max(r['dps'] for r in rows)
    assert len(calls)==10
    blocked=research_search(**{**args,"complete_catalog":False,"at_most":True})
    assert blocked["status"]=="BLOCKED_EVIDENCE" and len(calls)==10
    print(json.dumps({"cases":len(fixed)+len(dyn)+len(rows)+len(calls),
      "fixed_regressions":len(fixed),"dynamic_regressions":len(dyn),"mixed_loadouts":rows,
      "exact_three_ranking":out["ranking"],"comparison":out["comparison"],
      "at_most_three_ranking":upto["ranking"],"at_most_comparison":upto["comparison"],
      "incomplete_catalog_blocks":True,"scope":"historical_hypothesis_and_synthetic_items_only",
      "product_release_allowed":False,"status":"PASS"},sort_keys=True))

if __name__=="__main__":
    main(sys.argv[1])
