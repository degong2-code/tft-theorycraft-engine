"""Synthetic native-stat-to-combat vertical slice, using pinned upstream MIT code.

The attacker and items are artificial. Precomputes one immutable AD stat and
passes it to the upstream combat engine; does not model live item hooks.
"""
from dataclasses import replace
from math import isclose
from fractions import Fraction
from itertools import combinations_with_replacement
import json
import sys

from engine.native_stats import NativeStatModifier, reduce_modifiers
from engine.combat import CombatSimulator, EventKind, place_team
from engine.hexgrid import Board
from engine.items import ItemRegistry
from engine.loader import load_all
from engine.unit import UnitInstance
from coverage_guard import Assessment
from research_optimizer import research_search


def mod(operation, value, channel=0, qualified=True):
    return NativeStatModifier("synthetic_ad", operation, channel, value, qualified)


def native_checks():
    cases = [
        (100, [mod("MultiplyAdditive",1.2)]*2, 140),
        (100, [mod("MultiplyCompound",1.2)]*2, 144),
        (100, [mod("AddBase",50),mod("MultiplyCompound",1.2,1)],180),
        (100, [mod("MultiplyCompound",1.2),mod("AddBase",50,1)],170),
        (100, [mod("AddBase",30,qualified=False)],100),
        (100, [mod("Override",40),mod("AddBase",10)],40),
        (100, [mod("Minimum",80)],80),
        (100, [mod("Maximum",120)],120),
        (100, [mod("DivideAdditive",2)],50),
        (100, [mod("AddFinal",20)],120),
    ]
    for base, modifiers, expected in cases:
        assert isclose(reduce_modifiers(base,modifiers),expected,rel_tol=1e-6), expected
    return len(cases)


def main(path):
    checks = native_checks()
    data = load_all(path)
    registry = ItemRegistry(data.items, data.config.max_items_per_unit)
    base = data.champions["TFT17_Kindred"]
    dummy_base = data.champions["TFT17_Poppy"]
    attacker_base = replace(base, traits=(), ability=None, stats=replace(
        base.stats, health=(1000.,)*3, attack_damage=(100.,)*3,
        attack_speed=1., crit_chance=0., crit_damage=1., starting_mana=0.,
        max_mana=1e6, mana_per_attack=0.))
    dummy = replace(dummy_base, traits=(), ability=None, stats=replace(
        dummy_base.stats, health=(1e6,)*3, armor=0., magic_resist=0.,
        attack_damage=(0.,)*3, attack_speed=.01, starting_mana=0.,
        max_mana=1e6, mana_per_attack=0., crit_chance=0.))
    dt = data.config.combat.tick_seconds
    ticks = round(10/dt)
    assert isclose(ticks*dt,10)
    cfg = replace(data.config.combat, max_duration_seconds=(ticks-.5)*dt,
                  sudden_death_start_seconds=110)
    catalog = ("flat","amp","ratio")
    ops = {"flat":mod("AddBase",20), "amp":mod("MultiplyCompound",1.25,2),
           "ratio":mod("MultiplyAdditive",1.5,1)}
    def oracle(ids):
        return (Fraction(100)+20*ids.count("flat")) * (1+Fraction(1,2)*ids.count("ratio")) * Fraction(5,4)**ids.count("amp")
    counts = []
    calls = 0
    def evaluate(ids, seed):
        nonlocal calls
        calls += 1
        ad = reduce_modifiers(100,[ops[i] for i in ids])
        assert isclose(ad,float(oracle(ids)),rel_tol=1e-6)
        actor = UnitInstance(replace(attacker_base,stats=replace(attacker_base.stats,attack_damage=(ad,)*3)),1,registry=registry)
        target = UnitInstance(dummy,1,registry=registry)
        board = Board()
        place_team([actor],[(0,3)],team=0,board=board)
        place_team([target],[(0,3)],team=1,board=board)
        sim = CombatSimulator([actor],[target],data,seed=seed,board=board,config=cfg)
        result = sim.run()
        assert result.ticks == ticks and isclose(result.duration,10)
        assert actor.alive and target.alive
        assert sim.damage_dealt.get(target.uid,0) == 0
        events = [e for e in result.log.of_kind(EventKind.DAMAGE) if e.actor==actor.uid and e.target==target.uid]
        assert events
        damage = sim.damage_dealt[actor.uid]
        assert isclose(damage, len(events)*float(oracle(ids)),rel_tol=1e-6)
        assert isclose(damage,1e6-target.current_hp,abs_tol=1e-6)
        counts.append(len(events))
        return damage/10
    # Verification flags here refer ONLY to explicitly synthetic math contracts.
    assessments = {i:Assessment("VERIFIED","synthetic arithmetic only") for i in catalog}
    args = dict(catalog=catalog,slots=3,fixed=(),legal=lambda ids:len(ids)<=3,
                assessments=assessments,scenario=Assessment("VERIFIED","synthetic"),
                seeds=(11,22),evaluate=evaluate,selected=("flat",),
                verified_build=True,complete_catalog=True)
    out = research_search(**args)
    assert out["status"]=="RESEARCH_SAMPLE_ONLY" and not out["product_release_allowed"]
    assert len(out["ranking"])==10 and calls==22 and len(set(counts))==1
    best=out["ranking"][0]
    assert oracle(best[0])==max(oracle(ids) for ids in combinations_with_replacement(catalog,3))
    expected_loss=(float(oracle(best[0]))-float(oracle(("flat",))))*counts[0]/10
    assert isclose(out["comparison"]["loss_dps"],expected_loss,rel_tol=1e-6)
    before=calls
    blocked=research_search(**{**args,"verified_build":False})
    assert blocked["status"]=="BLOCKED_EVIDENCE" and calls==before
    print(json.dumps({"scope":"synthetic_only","native_arithmetic_cases":checks,
        "candidate_count":len(out["ranking"]),"combat_trials":calls,"attack_events_per_trial":counts[0],
        "synthetic_best":best[0],"synthetic_best_dps":best[1],"comparison":out["comparison"],
        "unverified_build_blocks_before_combat":True,"product_release_allowed":False,"status":"PASS"},sort_keys=True))


if __name__=="__main__":
    main(sys.argv[1])
