"""Dynamic clock feasibility: synthetic periodic item, expiry, AS and snapshots.

Explicit hypothesis: attack period/windup sampled at attack start; AD at launch;
passive AP at impact. Expire then pulse then action at equal timestamps.
No casts, crits, death, overlapping attacks or unowned status lifetimes.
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
from engine.native_stats import NativeStatModifier
from engine.schema import ItemDef
from engine.unit import StatusEffect
from explicit_clock_adapter import build
from champion_timing_reference import historical

ITEM = "research_periodic_dynamic"
ABILITY = "research_dynamic_clock_passive"


@effects.register(ITEM, effects.EffectTrigger.PERIODIC)
def pulse(ctx):
    clock = ctx.sim.research_clock
    status = StatusEffect("research_pulse", remaining=float(clock.lifetime),
        native_modifiers=tuple(NativeStatModifier(name,"AddBase",1,value,
            attribute_owner="TFTDamageAttributes") for name,value in (
                ("AttackSpeed",.5),("AttackDamage",.5),("AbilityPower",.5))))
    ctx.source.add_status(status)
    clock.owned.append((status,clock.now+clock.lifetime))
    clock.schedule(clock.now+clock.lifetime,"expire")


@effects.register(ABILITY, effects.EffectTrigger.ON_ATTACK)
def passive(ctx):
    ctx.sim.deal_damage(ctx.source,ctx.target,.4*ctx.source.derived_stats().ability_power,
        DamageType.MAGIC,source_label="research_dynamic_passive",can_crit=False,
        trigger_effects=False)


class DynamicClock:
    priority={"expire":0,"pulse":1,"start":2,"launch":3,"hit":4}

    def __init__(self,data,duration,pulses,lifetime,copies):
        self.duration,self.lifetime=duration,lifetime
        self.now=F(0)
        self.queue,self.sequence,self.owned=[],count(),[]
        self.trace=[]
        self.copies=copies
        item=ItemDef(id=ITEM,display_name="Synthetic periodic modifier",is_component=False,
                     category="advanced",effect_id=ITEM)
        s=replace(historical(),duration=duration,period=F(1),windup=F(1,4),flight=F(1,4),
                  recovery=F(0),ad=F(100),passive=F(40),starting_mana=0,mana_cost=1000000)
        b=build(data,s,F(0),equipped=(item,)*copies,ability_id=ABILITY)
        self.sim,self.actor,self.target=b.sim,b.actor,b.target
        self.sim.research_clock=self
        self.schedule(F(0),"start")
        for t in pulses:
            self.schedule(t,"pulse")

    def schedule(self,t,kind,payload=None):
        assert t>=self.now
        heappush(self.queue,(t,self.priority[kind],next(self.sequence),kind,payload))

    def expire(self):
        # The scheduler owns exact deadlines. Reuse upstream expiry/cache invalidation
        # without decrementing a floating duration repeatedly. No other statuses allowed.
        assert {id(s) for s in self.actor.status_effects}=={id(s) for s,_ in self.owned}
        for s,end in self.owned:
            s.remaining=float(max(F(0),end-self.now))
        self.actor.tick_statuses(0)
        self.owned=[(s,end) for s,end in self.owned if end>self.now]
        assert {id(s) for s in self.actor.status_effects}=={id(s) for s,_ in self.owned}

    def run(self):
        while self.queue and self.queue[0][0]<=self.duration:
            self.now,_,_,kind,payload=heappop(self.queue)
            self.sim.t=float(self.now)
            self.sim.tick_index+=1
            self.expire()
            assert self.actor.alive and self.target.alive
            if kind=="expire":
                continue
            if kind=="pulse":
                before=len(self.owned)
                self.sim._fire_item_triggers(self.actor,effects.EffectTrigger.PERIODIC)
                assert len(self.owned)-before==self.copies
            elif kind=="start":
                aspeed=F(self.actor.derived_stats().attack_speed)
                assert F(1)<=aspeed<=F(2)
                period=1/aspeed
                windup=period/4
                assert windup+F(1,4)<=period
                self.trace.append((self.now,"start",aspeed))
                self.schedule(self.now+windup,"launch")
                self.schedule(self.now+period,"start")
            elif kind=="launch":
                ad=self.actor.derived_stats().attack_damage
                self.trace.append((self.now,"launch",F(ad)))
                self.schedule(self.now+F(1,4),"hit",ad)
            elif kind=="hit":
                ap=self.actor.derived_stats().ability_power
                before=self.target.current_hp
                self.sim._land_attack(self.actor,self.target,payload,DamageType.PHYSICAL,False)
                loss=payload+.4*ap
                assert isclose(before-self.target.current_hp,loss,abs_tol=1e-6)
                self.trace.append((self.now,"hit",F(payload)))
                self.trace.append((self.now,"passive",F(ap)*F(2,5)))
        self.now=self.duration
        self.sim.t=float(self.now)
        self.expire()
        return self.trace


def oracle(duration,pulses,lifetime,copies):
    # Independent closed interval membership calculation, no engine/event queue.
    def n(t):
        return copies*sum(start<=t<start+lifetime for start in pulses)
    out=[]
    t=F(0)
    while t<=duration:
        speed=1+F(n(t),2)
        period=1/speed
        launch=t+period/4
        hit=launch+F(1,4)
        out.append((t,"start",speed))
        if launch<=duration:
            ad=100+50*n(launch)
            out.append((launch,"launch",F(ad)))
            if hit<=duration:
                out.extend(((hit,"hit",F(ad)),(hit,"passive",F(40+20*n(hit)))))
        t+=period
    return sorted(out)


def verify(data,name,duration,pulses,lifetime,copies):
    clock=DynamicClock(data,duration,pulses,lifetime,copies)
    try:
        actual=clock.run()
        expected=oracle(duration,pulses,lifetime,copies)
        assert sorted(actual)==expected,(name,actual,expected)
        damage=sum(v for _,k,v in expected if k in ("hit","passive"))
        assert isclose(clock.sim.damage_dealt.get(clock.actor.uid,0),float(damage),abs_tol=1e-6)
        assert isclose(1e6-clock.target.current_hp,float(damage),abs_tol=1e-6)
        logs=[e for e in clock.sim.log.events if e.actor==clock.actor.uid]
        for kind,via in (("hit","auto"),("passive","research_dynamic_passive")):
            got=[(e.t,e.detail["hp_lost"]) for e in logs if e.kind==EventKind.DAMAGE and e.detail["via"]==via]
            want=[(round(float(t),4),float(v)) for t,k,v in expected if k==kind]
            assert got==want,(name,kind,got,want)
        assert not any(e.kind==EventKind.CAST for e in logs)
        assert clock.sim.damage_dealt.get(clock.target.uid,0)==0
        assert len(clock.actor.status_effects)==copies*sum(t<=duration<t+lifetime for t in pulses)
        return {"name":name,"copies":copies,"seconds":float(duration),"damage":float(damage),
                "dps":float(damage/duration),"hits":sum(k=="hit" for _,k,_ in expected),
                "end_as":clock.actor.derived_stats().attack_speed,
                "trace":[[str(t),k,float(v)] for t,k,v in expected] if name=="expiry_at_impact" else None}
    finally:
        clock.sim._dispose_native_levels()


def main(path):
    data=load_all(path)
    cases=[
        ("baseline",F(4),(F(1,4),F(1),F(5,4),F(2)),F(1,2),0),
        ("overlapping_pulses",F(4),(F(1,4),F(1),F(5,4),F(2)),F(1,2),1),
        ("expiry_at_impact",F(1,2),(F(1,4),),F(1,4),1),
        ("before_impact",F(4999,10000),(F(1,4),),F(1,4),1),
        ("duplicate_item",F(4),(F(0),F(1),F(2)),F(1,2),2),
        ("expiry_then_refresh",F(4),(F(0),F(1,2),F(1),F(3,2)),F(1,2),1),
        ("expiry_at_launch",F(1),(F(0),),F(1,6),1),
        ("expiry_at_horizon",F(3,4),(F(1,4),),F(1,2),1),
    ]
    rows=[verify(data,*c) for c in cases]
    assert rows[2]["damage"]==190 and rows[3]["damage"]==0
    print(json.dumps({"cases":len(rows),"rows":rows,"scope":"synthetic_only",
                      "product_release_allowed":False,"status":"PASS"},sort_keys=True))


if __name__=="__main__":
    main(sys.argv[1])
