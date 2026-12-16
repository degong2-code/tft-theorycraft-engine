"""Audit31: whole native step loop vs existing explicit timing adapter.

Compare controlled matched input stats and damage coefficients, intentionally
different timing policies. No assertion that either timing is live-correct.
No new scheduler, combat engine, ability or item hook.
"""
from dataclasses import replace
from fractions import Fraction as F
from math import isclose
from pathlib import Path
import json,sys
from engine.combat import EventKind
from engine.hexgrid import distance
from engine.loader import load_all
from engine.schema import ItemDef
from explicit_clock_adapter import build
from mechanism_slice import DeclarativeClock,compile_item
from projectile_slice import GUINSOO
from probability_slice import S

SC=replace(S,duration=F(10),passive=F(0),mana_cost=10000)
SPECS=(((0,3),0.,0.),((0,2),0.,0.))
HP=(20000,20000)
NATIVE_G=replace(GUINSOO,effect_id="guinsoos_stacking_attack_speed")
CRIT=ItemDef(id="SYNTH_NATIVE_CRIT",display_name="Synthetic crit",is_component=False,
    category="advanced",stats={"crit_chance":.5})

def summary(sim,actor,targets,health,s):
    logs=[e for e in sim.log.events if e.actor==actor.uid]
    attacks=[e for e in logs if e.kind==EventKind.ATTACK]
    damage=[e for e in logs if e.kind==EventKind.DAMAGE]
    casts=[e for e in logs if e.kind==EventKind.CAST]
    loss=[h-t.current_hp for h,t in zip(health,targets)]
    assert isclose(sum(loss),sim.damage_dealt.get(actor.uid,0),abs_tol=.005)
    assert not any(e.kind==EventKind.CAST_SKIPPED for e in logs)
    assert all(0<=e.t<=float(s.duration)+.0001 for e in logs)
    return {"total_damage":sum(loss),"total_dps":sum(loss)/float(s.duration),
        "per_target":loss,"attacks":[e.t for e in attacks],
        "auto_hits":[e.t for e in damage if e.detail["via"]=="auto"],
        "casts":[e.t for e in casts],"spell_hits":[e.t for e in damage if e.detail["via"] in ("ability","research_cast")],
        "crit_launches":sum(bool(e.detail["crit"]) for e in attacks),
        "end_as":actor.derived_stats().attack_speed,"mana":actor.current_mana,
        "dead_targets":sum(not t.alive for t in targets),"finished":sim._finished,
        "damage_trace":[[e.t,e.detail["via"],e.detail["hp_lost"]] for e in damage]}

def native(data,s,dt,equipped=(),health=HP,seed=11):
    # Native target selection, launch, projectile, cast, timers, status tick.
    # Match fixed flight of the primary in the nonmoving comparison via
    # the documented hex-distance config; second target has its own travel.
    b=build(data,s,F(0),equipped=equipped,ability_id="single_target_magic_damage",
        ability_params={"damage":float(s.active),"ap_ratio":1.0},seed=seed,
        target_specs=SPECS,target_max_health=health)
    sim,actor=b.sim,b.actor
    targets=tuple(sim.teams[1])
    try:
        assert distance(actor.position,targets[0].position)>0
        sim.config=replace(sim.config,projectile_hexes_per_second=distance(actor.position,targets[0].position)/float(s.flight))
        actor.target_uid=targets[0].uid
        assert s.duration%dt==0
        for _ in range(int(s.duration/dt)):
            if sim._finished:break
            sim.step(float(dt))
        return summary(sim,actor,targets,health,s)
    finally:sim._dispose_native_levels()

def explicit(data,s,guinsoo):
    row=json.loads(Path(__file__).with_name("mechanism_catalog.json").read_text())["items"]["guinsoo"]
    defs={"g":compile_item(row)}
    c=DeclarativeClock(data,s,("g",) if guinsoo else (),SPECS,HP,
        definitions=defs,splash_at_100=F(0))
    try:
        c.run()
        return summary(c.sim,c.actor,c.targets,HP,s)
    finally:c.sim._dispose_native_levels()

def main(path):
    data=load_all(path)
    results=[]
    for name,s,g in (("fixed_auto",SC,False),("dynamic_as",SC,True),
            ("cast",replace(SC,mana_cost=23),False),("dynamic_as_cast",replace(SC,mana_cost=23),True)):
        reference=explicit(data,s,g)
        runs=[]
        for dt in (F(1,8),F(1,16),F(1,32)):
            r=native(data,s,dt,(NATIVE_G,) if g else ())
            assert r["attacks"] and r["auto_hits"] and r["dead_targets"]==0
            if g:assert isclose(r["end_as"],1.8,abs_tol=1e-5)
            else:assert isclose(r["end_as"],1,abs_tol=1e-6)
            if s.mana_cost==10000:assert not r["casts"]
            else:assert r["casts"]
            runs.append({"dt":str(dt),**r})
        if name=="fixed_auto":
            assert reference["attacks"][0]==.25
            assert all(r["attacks"][0]==1 for r in runs)
            assert all(r["auto_hits"][0]==1.25 for r in runs)
        results.append({"name":name,"explicit":reference,"native":runs})
    # Actual autonomous finite death and retarget; fixed horizon DPS.
    finite=native(data,SC,F(1,16),health=(150,300))
    assert finite["dead_targets"]==2 and finite["finished"]
    assert finite["per_target"]==[150,300] and finite["total_dps"]==45
    # Reproducibility within the same native engine, not cross-engine RNG identity.
    a=native(data,SC,F(1,16),(CRIT,),seed=17)
    b=native(data,SC,F(1,16),(CRIT,),seed=17)
    assert a==b
    print(json.dumps({"cases":19,"status":"PASS","scope":"synthetic_native_step_vs_explicit_timing_sensitivity",
        "results":results,"finite":finite,"seed_replay":{"seed":17,"equal":True,"crit_launches":a["crit_launches"],"total_dps":a["total_dps"]},
        "global_search_blocked":True,"product_release_allowed":False},sort_keys=True))
if __name__=="__main__":main(sys.argv[1])
