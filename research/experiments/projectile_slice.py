"""Audit20: native projectile queue + separate action phase and Guinsoo.

Opt-in historical hypothesis, not a verified live attack timing rule.
Snapshot cadence at attack start; actor recovery scales with speed, flight
independent. Committed shots survive casts, not source/target death.
"""
from dataclasses import replace
from fractions import Fraction as F
from itertools import permutations
from math import isclose
import json
import sys
from engine import effects
from engine.combat import EventKind
from engine.loader import load_all
from engine.schema import ItemDef
from engine.items import ItemRegistry,ItemError
from champion_timing_reference import historical
from burn_slice import BurnClock,POOL,SPECS,verify,reference,FiniteHealthBoundary
from loadout_search import loadouts

GID="research_s19_guinsoo"
GUINSOO=ItemDef(id="DA_GuinsoosRageblade",display_name="Guinsoo's Rageblade",
    category="advanced",is_component=False,stats={"ability_power":10,"attack_speed_pct":.1},
    effect_id=GID,params={"AttackSpeedPerStack":7,"NativeFirstTickAfterInterval":True})
DEFS={**POOL,"guinsoo":GUINSOO}
HP=(20000,12000,16000,1000)

@effects.register(GID,effects.EffectTrigger.PERIODIC)
def guinsoo(ctx):
    before={id(s) for s in ctx.source.status_effects}
    effects.guinsoos_stacking_attack_speed(ctx)
    clock=ctx.sim.research_clock
    for status in ctx.source.status_effects:
        if id(status) not in before:
            assert status.source=="guinsoos_stack"
            clock.owned.append((status,clock.s.duration+1))

class ProjectileClock(BurnClock):
    projectile_mode=True
    def __init__(self,data,s,ids,specs,healths):
        self.flight_deadlines={}
        self.max_in_flight=0
        super().__init__(data,s,ids,specs,healths,definitions=DEFS)
    def run(self):
        trace=super().run()
        assert set(self.flight_deadlines)=={id(p) for p in self.sim.projectiles}
        assert all(t>self.s.duration for t in self.flight_deadlines.values())
        stacks=[x for x in self.actor.status_effects if x.source=="guinsoos_stack"]
        assert len(stacks)==self.ids.count("guinsoo")*int(self.s.duration)
        return trace

def speed(s,ids,t):
    bonus=F(15*ids.count("void")+45*ids.count("red")+10*ids.count("guinsoo"),100)
    bonus+=F(7*ids.count("guinsoo"),100)*(t//1)
    return min(F(5), (1+bonus)/s.period)

def phase_end(s,ids,start,work):
    """Progress-preserving, piecewise-constant AS alternative (oracle only).

    Work is measured in attack cycles; integrate at each stack boundary.
    No approximation to actual game ticks or assertion of live correctness.
    """
    if work<0:
        raise ValueError("negative attack work")
    if "guinsoo" not in ids:
        return start+work/speed(s,ids,start)
    t=start
    while work:
        rate=speed(s,ids,t)
        boundary=F(t//1+1)
        available=(boundary-t)*rate
        if work<=available:
            return t+work/rate
        work-=available
        t=boundary
    return t

def timeline(s,ids,*,progress=False):
    """Independent action-boundary recurrence with a pending impact ledger.

    No engine calls or shared event queue. Merge resource tick and impact
    streams up to each decision boundary. Exact rational damage and timing.
    """
    r,j,a,v,m,g=(ids.count(i) for i in ("deathcap","shojin","archangel","void","morello","guinsoo"))
    def ap(t):
        return (100+60*r+18*j+30*a+35*v+20*m+10*g+20*a*(t//5))*(1+F(15*r,100))
    ad=s.ad*(1+F(18*j,100))
    regen=j+a+v+m
    resource=F(s.starting_mana)
    now=lock=F(0)
    tick=F(1,4)
    trace=[]
    pending=[]
    def emit(t,k,d=0,res=None):
        if t<=s.duration:
            trace.append((t,k,F(d),res))
    def advance(limit):
        nonlocal tick,resource
        limit=min(limit,s.duration)
        while True:
            # Pending impacts are appended in action order; stable tie ordering.
            event=min(enumerate(pending),key=lambda e:(e[1][0],e[0]),default=None)
            next_impact=event[1][0] if event else s.duration+1
            next_regen=tick if regen else s.duration+1
            t=min(next_impact,next_regen)
            if t>limit:
                break
            if next_regen<=next_impact:
                if t>=lock:
                    resource+=F(regen,4)
                tick+=F(1,4)
                continue
            _,kind=pending.pop(event[0])
            if kind=="attack":
                emit(t,"attack_hit",ad)
                emit(t,"passive_hit",s.passive*ap(t)/100)
                if t>=lock:
                    resource+=s.mana_per_hit+5*j
            else:
                emit(t,"cast_hit",s.active*ap(t)/100)
    while now<=s.duration:
        advance(now)
        if now>=lock and resource>=s.mana_cost:
            resource-=s.mana_cost
            emit(now,"cast_start",res=resource)
            pending.append((now+s.cast_effect_delay,"cast"))
            lock=now+s.mana_lock
            now+=s.cast_action
            continue
        period=1/speed(s,ids,now)
        ratio=period/s.period
        if progress:
            launch=phase_end(s,ids,now,s.windup/s.period)
            ready=phase_end(s,ids,now,(s.windup+s.flight+s.recovery)/s.period)
            next_start=phase_end(s,ids,now,F(1))
        else:
            launch=now+s.windup*ratio
            ready=launch+(s.flight+s.recovery)*ratio
            next_start=now+period
        assert ready<=next_start
        emit(now,"attack_start")
        emit(launch,"launch")
        pending.append((launch+s.flight,"attack"))
        advance(ready)
        now=ready if ready>=lock and resource>=s.mana_cost else next_start
    advance(s.duration)
    return trace,ap(s.duration),resource

def checked(data,s,ids):
    result=verify(data,s,ids,SPECS,HP,clock_cls=ProjectileClock,trace_model=timeline)
    assert isclose(result["end_as"],float(speed(s,ids,s.duration)),abs_tol=1e-6)
    trace,_,_=timeline(s,ids)
    assert result["attacks"]==sum(k=="attack_hit" for _,k,_,_ in trace)
    assert result["casts"]==sum(k=="cast_hit" for _,k,_,_ in trace)
    return result

def search(data,s,legal):
    multisets=tuple(ids for k in range(4) for ids in loadouts(POOL,k,(),legal))
    assert len(multisets)==84
    orders=tuple(order for ids in multisets for order in sorted(set(permutations(ids))))
    assert len(orders)==259
    # Fail before engine execution if any candidate cannot survive the horizon.
    exact={}
    for ids in orders:
        _,totals,*_=reference(s,ids,SPECS,HP,trace_model=timeline)
        exact[ids]=(totals[0]/s.duration,sum(totals)/s.duration)
    rows={ids:checked(data,s,ids) for ids in orders}
    rank={}
    for policy in ("EXACT","AT_MOST"):
        candidates=[ids for ids in orders if policy=="AT_MOST" or len(ids)==3]
        for i,obj in enumerate(("primary","total")):
            value=max(exact[ids][i] for ids in candidates)
            tied=sorted(ids for ids in candidates if exact[ids][i]==value)
            rank[policy+":"+obj]={"ids":tied[0],"dps":float(value),"ties":tied}
    return {"multisets":len(multisets),"evaluated":len(rows),"rankings":rank,
        "max_in_flight":max(r["max_in_flight"] for r in rows.values())}

def probe_fizzle(data):
    # Directly exercise the same upstream projectile launch/ticker on a death
    # boundary. This does not implement retargeting in the fixed-target clock.
    c=ProjectileClock(data,historical(10),(),SPECS,HP)
    try:
        c.sim._auto_attack(c.actor,c.target)
        assert len(c.sim.projectiles)==1
        before=c.actor.current_mana
        c.target.alive=False
        c.target.current_hp=0
        c.sim._advance_projectiles(100)
        assert not c.sim.projectiles and c.actor.current_mana==before
        assert any(e.kind==EventKind.PROJECTILE_FIZZLE for e in c.sim.log.events)
        assert not c.sim.damage_dealt.get(c.actor.uid,0)
        return True
    finally:
        c.sim._dispose_native_levels()

def main(path):
    data=load_all(path)
    registry=ItemRegistry({**data.items,**{i.id:i for i in DEFS.values()}},data.config.max_items_per_unit)
    def legal(ids):
        try:
            registry.validate_loadout(tuple(DEFS[i].id for i in ids))
        except ItemError:
            return False
        return True
    results=[]
    count=0
    for sec in (10,30):
        s=historical(sec)
        full=search(data,s,legal)
        count+=full["evaluated"]
        rows=[checked(data,s,ids) for ids in ((),("guinsoo",),("guinsoo",)*2,("guinsoo",)*3,
              ("archangel","guinsoo","shojin"),("guinsoo","red","void"),("guinsoo","morello","red"))]
        count+=len(rows)
        results.append({"seconds":sec,"six_item_pool":full,"guinsoo_cases":rows})
    # Deliberately long flight to force true simultaneous in-flight projectiles.
    long=replace(historical(10),flight=F(1),recovery=F(0))
    overlap=checked(data,long,("red",)*3)
    assert overlap["max_in_flight"]>=2
    assert probe_fizzle(data)
    # Unmodified base AS must reproduce the old no-item path.
    old=verify(data,historical(10),(),SPECS,HP)
    assert isclose(results[0]["guinsoo_cases"][0]["total_dps"],old["total_dps"],abs_tol=.0005)
    print(json.dumps({"cases":count+3,"evaluated":count,"results":results,
        "long_flight":overlap,"native_fizzle":True,"legacy_baseline_equal":True,
        "global_search_blocked":True,"product_release_allowed":False,
        "scope":"separate_actor_phase_hypothesis_not_live_verified","status":"PASS"},sort_keys=True))

if __name__=="__main__":
    main(sys.argv[1])
