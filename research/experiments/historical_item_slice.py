"""Historical Set 19 item slice, not live verification or a full item pool.

Three actual item definitions reconstructed from public factual fields.
Hypotheses: AP multipliers add, 0.25s regen ticks, ordinary mana lock/overflow,
cast decisions at existing action boundaries; AP evaluated at impact.
"""
from dataclasses import replace
from fractions import Fraction as F
from itertools import count
from math import isclose
import json
import sys
from engine import effects
from engine.combat import EventKind
from engine.loader import load_all
from engine.items import ItemRegistry,ItemError
from engine.schema import ItemDef
from engine.native_stats import NativeStatModifier
from engine.unit import StatusEffect
from explicit_clock_adapter import build
from unified_clock_slice import Unified,ABILITY,q
from champion_timing_reference import historical
from loadout_search import loadouts
from coverage_guard import Assessment
from research_optimizer import research_search

CAP="research_s19_deathcap"
SHOJIN="research_s19_shojin"
STAFF="research_s19_archangel"

def catalog():
    return {
        "deathcap":ItemDef(id="DA_RabadonsDeathcap",display_name="Rabadon's Deathcap",is_component=False,
            category="advanced",stats={"ability_power":60},effect_id=CAP),
        "shojin":ItemDef(id="DA_SpearOfShojin",display_name="Spear of Shojin",is_component=False,
            category="advanced",stats={"attack_damage_pct":.18,"ability_power":18,"mana_regen":1},effect_id=SHOJIN),
        "archangel":ItemDef(id="DA_ArchangelsStaff",display_name="Archangel's Staff",is_component=False,
            category="advanced",stats={"ability_power":30,"mana_regen":1},effect_id=STAFF)}

def permanent(ctx,operation,value):
    clock=ctx.sim.research_clock
    # End past the finite research horizon; no expiry during this combat.
    end=clock.s.duration+1
    status=StatusEffect("research_permanent_item",remaining=float(end-clock.now),
        native_modifiers=(NativeStatModifier("AbilityPower",operation,1,value,
            attribute_owner="TFTDamageAttributes"),))
    ctx.source.add_status(status)
    clock.owned.append((status,end))

@effects.register(CAP,effects.EffectTrigger.ON_COMBAT_START)
def deathcap(ctx):
    # Upstream projects total AP/100, unlike original exported internal AP.
    # Apply the documented total-AP multiplier, not raw compensating AddFinal.
    ctx.source.add_status(StatusEffect("research_permanent_item",native_modifiers=(
        NativeStatModifier("AbilityPower","MultiplyAdditive",1,1.15,
            attribute_owner="TFTDamageAttributes"),)))

@effects.register(STAFF,effects.EffectTrigger.PERIODIC)
def archangel(ctx):
    if ctx.sim.research_clock.now%5==0:
        permanent(ctx,"AddBase",.2)

@effects.register(SHOJIN,effects.EffectTrigger.ON_ATTACK)
def shojin(ctx):
    ctx.sim.grant_mana(ctx.source,5,reason="research_shojin")

class HistoricalClock(Unified):
    def __init__(self,data,s,ids,*,target_specs=(((0,3),0.,0.),), definitions=None, target_max_health=None, **build_options):
        self.s=s
        self.now=self.locked_until=F(0)
        self.queue,self.sequence,self.owned=[],count(),[]
        self.trace=[]
        defs=catalog() if definitions is None else definitions
        b=build(data,s,F(0),equipped=tuple(defs[i] for i in ids),ability_id=ABILITY,target_specs=target_specs,
                target_max_health=target_max_health,**build_options)
        self.sim,self.actor,self.target=b.sim,b.actor,b.target
        self.sim.research_clock=self
        # Constructor already dispatched combat-start hooks, exactly once per copy.
        declarative=getattr(self,"declarative_mode",False)
        expected_start=sum(r["kind"] in ("start_ap_multiplier","start_stat_multiplier","precision","role_stats") for i in ids
            for r in defs[i].params.get("rules",())) if declarative else ids.count("deathcap")
        assert len(self.actor.status_effects)==expected_start
        self.owned=[(status,s.duration+1) for status in self.actor.status_effects]
        self.schedule(F(0),"decide")
        if declarative:
            times=set()
            for i in ids:
                for rule in defs[i].params.get("rules",()):
                    if rule["kind"]=="periodic_stat":
                        step=F(str(rule["interval"]))
                        times.update(step*k for k in range(1,int(s.duration//step)+1))
            for t in sorted(times):
                self.schedule(t,"pulse")
        elif ids.count("guinsoo"):
            for t in range(1,int(s.duration)+1):
                self.schedule(F(t),"pulse")
        elif ids.count("archangel"):
            for t in range(5,int(s.duration)+1,5):
                self.schedule(F(t),"pulse")
        if self.actor.derived_stats().mana_regen>0:
            for i in range(1,int(s.duration*4)+1):
                self.schedule(F(i,4),"regen")

def oracle(s,ids,*,regen_rate=None,flat_ap=0,compound_ap=False,
           regen_interval=F(1,4),regen_during_lock=False,discard_overflow=False,
           cast_start_ap=False,launch_ap=False):
    """Independent rational ledger; advance regen between action boundaries."""
    r,j,a=(ids.count(i) for i in ("deathcap","shojin","archangel"))
    if type(regen_interval) is not F or regen_interval<=0:
        raise ValueError("positive rational regen interval required")
    multiplier=F(115,100)**r if compound_ap else 1+F(15*r,100)
    def ap(t):
        return (100+60*r+18*j+30*a+20*a*(t//5)+flat_ap)*multiplier
    ad=s.ad*(1+F(18*j,100))
    regen= j+a if regen_rate is None else regen_rate
    now=lock=F(0)
    tick=regen_interval
    resource=F(s.starting_mana)
    trace=[]
    def emit(t,k,d=0,res=None):
        if t<=s.duration:
            trace.append((t,k,F(d),res))
    def advance(t):
        nonlocal tick,resource
        t=min(t,s.duration)
        while tick<=t and regen:
            if tick>=lock or regen_during_lock:
                resource+=regen*regen_interval
                emit(tick,"regen_gain",res=resource)
            else:
                emit(tick,"regen_blocked",res=resource)
            tick+=regen_interval
    while now<=s.duration:
        advance(now)
        if now>=lock and resource>=s.mana_cost:
            resource=F(0) if discard_overflow else resource-s.mana_cost
            emit(now,"cast_start",res=resource)
            hit=now+s.cast_effect_delay
            emit(hit,"cast_hit",s.active*ap(now if cast_start_ap else hit)/100)
            lock=now+s.mana_lock
            now+=s.cast_action
            continue
        start=now
        launch=start+s.windup
        hit=launch+s.flight
        ready=hit+s.recovery
        emit(start,"attack_start")
        emit(start,"speed",1/s.period)
        emit(launch,"launch")
        emit(launch,"launch_ad",ad)
        if hit>s.duration:
            break
        advance(hit)
        emit(hit,"attack_hit",ad)
        emit(hit,"passive_hit",s.passive*ap(launch if launch_ap else hit)/100)
        if hit>=lock:
            resource+=s.mana_per_hit+5*j
        emit(hit,"mana_gain" if hit>=lock else "mana_blocked",res=resource)
        if ready<=s.duration:
            advance(ready)
        emit(ready,"attack_ready")
        now=ready if ready>=lock and resource>=s.mana_cost else start+s.period
    advance(s.duration)
    return trace,ap(s.duration),resource

def verify(data,s,ids):
    c=HistoricalClock(data,s,ids)
    try:
        actual=c.run()
        expected,end_ap,end_mana=oracle(s,ids)
        got=sorted(e for e in actual if e[1]!="cast_spawn")
        want=sorted(expected)
        assert len(got)==len(want),(ids,len(got),len(want))
        for (t,k,d,r),(tt,kk,dd,rr) in zip(got,want):
            assert (t,k,r)==(tt,kk,rr) and isclose(float(d),float(dd),abs_tol=.0005),(ids,t,k,d,dd,r,rr)
        damage=sum(d for _,k,d,_ in want if k in ("attack_hit","passive_hit","cast_hit"))
        sim,actor,target=c.sim,c.actor,c.target
        assert isclose(sim.damage_dealt.get(actor.uid,0),float(damage),abs_tol=.005)
        assert isclose(1e6-target.current_hp,float(damage),abs_tol=.005)
        assert isclose(actor.derived_stats().ability_power,float(end_ap),abs_tol=.0005)
        assert isclose(actor.current_mana,float(end_mana),abs_tol=1e-6)
        logs=[e for e in sim.log.events if e.actor==actor.uid]
        for k,via in (("attack_hit","auto"),("passive_hit","research_passive"),("cast_hit","research_cast")):
            g=[(e.t,e.detail["hp_lost"]) for e in logs if e.kind==EventKind.DAMAGE and e.detail["via"]==via]
            w=[(round(float(t),4),float(d)) for t,kind,d,r in want if kind==k]
            assert len(g)==len(w)
            assert all(t==tt and isclose(d,dd,abs_tol=.001) for (t,d),(tt,dd) in zip(g,w)),(ids,k,g,w)
        assert [e.t for e in logs if e.kind==EventKind.CAST]==[round(float(t),4) for t,k,d,r in want if k=="cast_start"]
        assert not any(e.kind==EventKind.CAST_SKIPPED for e in logs)
        # Check mana ledger in actual engine; multiple same-time grants are aggregated.
        g={e.t:e.detail["total"] for e in logs if e.kind==EventKind.MANA}
        w={}
        for t,k,d,r in expected:
            if k in ("regen_gain","mana_gain"):
                w[round(float(t),4)]=float(r)
        assert g==w,(ids,g,w)
        return {"ids":ids,"seconds":float(s.duration),"damage":float(damage),"dps":float(damage/s.duration),
            "end_ap":float(end_ap),"casts":sum(k=="cast_start" for _,k,_,_ in want),
            "impacts":sum(k=="cast_hit" for _,k,_,_ in want)}
    finally:
        c.sim._dispose_native_levels()

def main(path):
    data=load_all(path)
    defs=catalog()
    registry=ItemRegistry({**data.items,**{i.id:i for i in defs.values()}},data.config.max_items_per_unit)
    def legal(ids):
        try:
            registry.validate_loadout(tuple(defs[i].id for i in ids))
        except ItemError:
            return False
        return True
    rows=[]
    for sec in (10,30):
        for k in range(4):
            for ids in loadouts(tuple(defs),k,(),legal):
                rows.append(verify(data,historical(sec),ids))
    assert len(rows)==40
    # Distinct patch counterfactual, not live data.
    delta=verify(data,replace(historical(),passive=F(50)),("deathcap","shojin"))
    calls=[]
    blocked=research_search(tuple(defs),3,(),legal,
        {i:Assessment("HANDLER_PRESENT","historical item hypothesis") for i in defs},
        Assessment("UNVERIFIED","historical clock"),(11,),lambda *a:calls.append(a),(),
        verified_build=False,complete_catalog=False)
    assert blocked["status"]=="BLOCKED_EVIDENCE" and not calls
    print(json.dumps({"cases":len(rows)+1,"rows":rows,"delta_only":delta,
        "global_search_blocked":True,"scope":"historical_19_1c_hypothesis_only",
        "product_release_allowed":False,"status":"PASS"},sort_keys=True))

if __name__=="__main__":
    main(sys.argv[1])
