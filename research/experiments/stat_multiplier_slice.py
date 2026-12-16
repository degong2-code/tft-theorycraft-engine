"""Audit25: common stat and resource multiplier integration, not live rules.

Native reducer / unit projection / grant_mana are reused. Rational oracle
covers fixed cadence, startup full HP, constant multipliers and no crit.
"""
from fractions import Fraction as F
from dataclasses import replace
from itertools import permutations
from math import isclose,prod
import json
import sys
from engine.loader import load_all
from engine.combat import EventKind
from mechanism_slice import compile_item,DeclarativeClock
from probability_slice import S,SPECS,HP

def rule(stat,factor,stacking="additive"):
    return {"kind":"start_stat_multiplier","stat":stat,"factor":factor,"stacking":stacking}

def row(name,stats,rules):
    return {"id":"SYNTH_"+name,"name":name,"stats":stats,"rules":rules}

ROWS={
    "a":row("a",{"attack_damage_pct":.6,"ability_power":60,"health":100},[
        rule("attack_damage",1.15),rule("ability_power",1.15),rule("max_health",1.1)]),
    "b":row("b",{"attack_damage_pct":.2,"ability_power":20,"health":50},[
        rule("attack_damage",1.15),rule("ability_power",1.15),rule("max_health",1.1)]),
    "c":row("c",{},[rule("attack_damage",1.2,"compound"),rule("ability_power",1.2,"compound"),
        rule("max_health",1.2,"compound")]),
    "r":row("r",{"mana_regen":2},[{"kind":"mana_gain_multiplier","factor":1.25},
        {"kind":"attack_mana","normal":2,"critical":2}]),
    "t":row("t",{"mana_regen":1},[{"kind":"mana_gain_multiplier","factor":1.2},
        {"kind":"initial_mana","amount":10}]),
    "d":row("d",{},[{"kind":"mana_gain_multiplier","factor":1.15}]),
}
DEFS={k:compile_item(v) for k,v in ROWS.items()}

def f(x):return F(str(x))

def oracle(s,ids,*,rows_by_id=ROWS,actor_role=None):
    # Independent rational calculation: flat stats, sum of factor increments
    # in the same group, then product of compound factors.
    rows=[rows_by_id[k] for k in ids]
    rules=[r for x in rows for r in x["rules"]]
    conditional=[r["matching"] if actor_role in r["roles"] else r["otherwise"] for r in rules if r["kind"]=="role_stats"]
    def stat(k):return sum((f(x["stats"].get(k,0)) for x in rows),F(0))+sum(f(x.get(k,0)) for x in conditional)
    def factor(k):
        a=[f(r["factor"]) for r in rules if r["kind"]=="start_stat_multiplier" and r["stat"]==k and r["stacking"]=="additive"]
        if k=="ability_power":a.extend(f(r["factor"]) for r in rules if r["kind"]=="start_ap_multiplier")
        b=[f(r["factor"]) for r in rules if r["kind"]=="start_stat_multiplier" and r["stat"]==k and r["stacking"]=="compound"]
        return (1+sum(x-1 for x in a))*prod(b)
    ad=s.ad*(1+stat("attack_damage_pct"))*factor("attack_damage")
    ap=(100+stat("ability_power"))*factor("ability_power")
    hp=(900+stat("health"))*factor("max_health")
    mf=prod(f(r["factor"]) for r in rules if r["kind"]=="mana_gain_multiplier")
    bonus=sum(f(r["normal"]) for r in rules if r["kind"]=="attack_mana")
    mana=F(s.starting_mana)+mf*sum(f(r["amount"]) for r in rules if r["kind"]=="initial_mana")
    now=lock=F(0);tick=F(1,4);events=[];casts=[];loss=[F(0),F(0)]
    def advance(t):
        nonlocal tick,mana
        while tick<=min(t,s.duration):
            if tick>=lock:mana+=stat("mana_regen")*mf/4
            tick+=F(1,4)
    def hit(t,i,label,d):
        if t<=s.duration and d:
            events.append((round(float(t),4),i,label,float(d)))
            loss[i]+=d
    while now<=s.duration:
        advance(now)
        if now>=lock and mana>=s.mana_cost:
            mana-=s.mana_cost;lock=now+s.mana_lock;casts.append(round(float(now),4))
            hit(now+s.cast_effect_delay,0,"research_cast",s.active*ap/100)
            hit(now+s.cast_effect_delay,1,"research_splash",ap)
            now+=s.cast_action
        else:
            impact=now+s.windup+s.flight
            if impact>s.duration:break
            advance(impact)
            hit(impact,0,"auto",ad);hit(impact,0,"research_passive",s.passive*ap/100)
            if impact>=lock:mana+=(s.mana_per_hit+bonus)*mf
            now+=s.period
    advance(s.duration)
    return {"ad":ad,"ap":ap,"hp":hp,"mana_factor":mf,"mana":mana,"loss":loss,"events":events,"casts":casts,"armor":20+stat("armor"),"mr":20+stat("magic_resist")}

def verify(data,s,ids,*,rows_by_id=ROWS,definitions=DEFS,actor_role=None):
    expected=oracle(s,ids,rows_by_id=rows_by_id,actor_role=actor_role)
    c=DeclarativeClock(data,s,ids,SPECS,HP,definitions=definitions,splash_at_100=F(100),actor_role=actor_role)
    try:
        c.run()
        stat=c.actor.derived_stats()
        actual={"ad":stat.attack_damage,"ap":stat.ability_power,"hp":stat.max_health,
            "mana_factor":1+c.actor.mana_gain_bonus,"mana":c.actor.current_mana}
        if actor_role is not None:
            actual.update(armor=stat.armor,mr=stat.magic_resist)
        for k,v in actual.items():
            assert isclose(v,float(expected[k]),abs_tol=.002,rel_tol=0),(ids,k,v,expected[k])
        assert isclose(c.actor.current_hp,float(expected["hp"]),abs_tol=.002)
        logs=[e for e in c.sim.log.events if e.actor==c.actor.uid]
        damage=[(e.t,next(i for i,t in enumerate(c.targets) if t.uid==e.target),e.detail["via"],e.detail["hp_lost"]) for e in logs if e.kind==EventKind.DAMAGE]
        assert len(damage)==len(expected["events"]),(ids,damage,expected["events"])
        for a,b in zip(damage,expected["events"]):
            assert a[:3]==b[:3] and isclose(a[3],b[3],abs_tol=.003),(ids,a,b)
        assert [e.t for e in logs if e.kind==EventKind.CAST]==expected["casts"]
        losses=[h-t.current_hp for h,t in zip(HP,c.targets)]
        assert all(isclose(a,float(b),abs_tol=.005) for a,b in zip(losses,expected["loss"]))
        return {**actual,"ids":ids,"casts":len(expected["casts"]),"total_dps":sum(losses)/float(s.duration)}
    finally:
        c.sim._dispose_native_levels()

def main(path):
    data=load_all(path)
    cases=[(),("a",),("a","a"),("b",),("a","b"),("a","a","a"),("r",),("t",),("r","t"),("t","r"),("d","d"),("r","r","t")]
    cases+=list(permutations(("a","b","c")))+list(permutations(("a","r","t")))
    results=[verify(data,S,ids) for ids in cases]
    # Independent explicit hand anchors; flat then additive group then compound.
    x=next(r for r in results if r["ids"]==("a","b","c"))
    assert isclose(x["ad"],280.8,abs_tol=.002) and isclose(x["ap"],280.8,abs_tol=.002)
    assert isclose(x["hp"],1512,abs_tol=.002)
    y=next(r for r in results if r["ids"]==("d","d"))
    assert isclose(y["mana_factor"],1.3225,abs_tol=1e-8)
    # Same nominal factor must distinguish additive versus compound.
    z=next(r for r in results if r["ids"]==("a","a"))
    assert isclose(z["ad"],286,abs_tol=.002)
    bad=[rule("unknown",1.2),rule("attack_damage",.9),rule("ability_power",1.2,"unknown"),
         {"kind":"mana_gain_multiplier","factor":float("inf")},{"kind":"initial_mana","amount":-1}]
    for r in bad:
        try:compile_item(row("bad",{},[r]))
        except ValueError:pass
        else:raise AssertionError("bad multiplier accepted")
    print(json.dumps({"cases":len(results)+len(bad),"engine_oracle_cases":len(results),
        "invalid_rejected":len(bad),"results":results,"status":"PASS","global_search_blocked":True,
        "product_release_allowed":False,"scope":"synthetic_startup_stat_and_resource_multipliers"},sort_keys=True))

if __name__=="__main__":main(sys.argv[1])
