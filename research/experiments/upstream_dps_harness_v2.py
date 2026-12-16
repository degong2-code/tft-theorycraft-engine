"""Independent adapter feasibility audit; uses upstream historical test fixtures only.

Not a Set 19 simulator or item recommendation. Execute against the pinned MIT
engine in an isolated container. Reports aggregates, not upstream fixture values.
"""
from dataclasses import replace
from itertools import product
from collections import Counter
from loadout_search import loadouts, rank, compare
from coverage_guard import Assessment, assess_catalog, gate
from engine import effects
from math import isclose
from statistics import mean, median
from time import perf_counter
import json
import sys

from engine.combat import CombatSimulator, EventKind, place_team
from engine.hexgrid import Board
from engine.items import ItemError, ItemRegistry
from engine.loader import load_all
from engine.unit import UnitInstance


def main(path):
    data = load_all(path)
    registry = ItemRegistry(data.items, data.config.max_items_per_unit)
    candidates = sorted(i.id for i in data.items.values() if i.category == "advanced")
    def legal(ids):
        try:
            registry.validate_loadout(ids)
        except ItemError:
            return False
        return True

    n = len(candidates)
    groups = {k: loadouts(candidates, k, (), legal) for k in range(4)}
    ordered_groups = {k: loadouts(candidates, k, (), legal, ordered=True) for k in range(4)}
    # Independent ordered oracle: count multiplicity with upstream legality.
    for k in range(4):
        oracle = {tuple(sorted(ids)) for ids in product(candidates, repeat=k) if legal(ids)}
        assert set(groups[k]) == oracle
    fixed_checks = 0
    for k in range(4):
        for f in range(k+1):
            for fixed in groups[f]:
                expected = {ids for ids in groups[k] if not (Counter(fixed) - Counter(ids))}
                assert set(loadouts(candidates, k, fixed, legal)) == expected
                fixed_checks += 1
    missing = sorted({data.items[i].effect_id for i in candidates if data.items[i].effect_id
                      and not effects.is_implemented(data.items[i].effect_id, params=data.items[i].params)})

    assessments = assess_catalog([data.items[i] for i in candidates], effects.is_implemented)
    coverage = {k: gate(groups[k], assessments, Assessment('HISTORICAL_FIXTURE', 'not live'), verified_build=False) for k in range(4)}
    assert all(not x['global_optimum_allowed'] for x in coverage.values())
    assert coverage[3]['missing_handler_candidates'] > 0
    # Diagnostic timings below deliberately retain incomplete candidates; never release rankings.
    # Deliberately artificial inert, high-HP target; not an actual champion.
    base = data.champions["TFT17_Poppy"]
    dummy = replace(base, traits=(), ability=None, stats=replace(
        base.stats, health=(1e6,) * 3, attack_damage=(0.0,) * 3,
        attack_speed=0.01, starting_mana=0, max_mana=1e6, mana_per_attack=0))
    dt = data.config.combat.tick_seconds
    ticks = round(10 / dt)
    assert isclose(ticks * dt, 10)
    duration = ticks * dt
    # Upstream run() adds one tick to int(max_duration / dt).
    # Midpoint avoids floating point boundary ambiguity; assert actual ticks.
    cfg = replace(data.config.combat, max_duration_seconds=(ticks - 0.5) * dt,
                  sudden_death_start_seconds=duration + 100)
    seeds = (11, 22, 33)
    champs = ("TFT17_Kindred", "TFT17_Talon")
    elapsed = []
    max_log_delta = 0.0

    def trial(champ, ids, seed):
        nonlocal max_log_delta
        start = perf_counter()
        board = Board()
        actor = UnitInstance(data.champions[champ], 2, [data.items[i] for i in ids], registry=registry)
        target = UnitInstance(dummy, 1, registry=registry)
        place_team([actor], [(0, 3)], team=0, board=board)
        place_team([target], [(0, 3)], team=1, board=board)
        sim = CombatSimulator([actor], [target], data, seed=seed, board=board, config=cfg)
        result = sim.run()
        assert result.ticks == ticks and isclose(result.duration, duration)
        assert actor.alive and target.alive
        events = [e for e in result.log.of_kind(EventKind.DAMAGE)
                  if e.actor == actor.uid and e.target == target.uid]
        assert events and all(0 <= e.t <= duration + 1e-8 for e in events)
        assert not any(e.actor == target.uid and e.kind == EventKind.CAST for e in result.log.events)
        assert sim.damage_dealt.get(target.uid, 0) == 0
        hp_loss = sim.damage_dealt.get(actor.uid, 0)
        logged = sum(e.detail["hp_lost"] for e in events)
        delta = abs(hp_loss - logged)
        assert delta <= len(events) * .0005 + 1e-7, (delta, len(events))
        assert isclose(hp_loss, 1e6 - target.current_hp, abs_tol=1e-6)
        max_log_delta = max(max_log_delta, delta)
        elapsed.append(perf_counter() - start)
        return hp_loss / duration

    order_mismatches = 0
    order_checked = 0
    summaries = []
    for champ in champs:
        rows = {k: rank(groups[k], seeds, lambda ids, seed: trial(champ, ids, seed)) for k in range(4)}
        best = rows[3][0]
        baseline = rows[0][0][1]
        assert isclose(trial(champ, best[0], seeds[0]), best[2][0], abs_tol=1e-10)
        for k in range(4):
            lookup = {ids: samples[0] for ids, _, samples in rows[k]}
            for ids in ordered_groups[k]:
                canonical = tuple(sorted(ids))
                if ids != canonical:
                    order_checked += 1
                    if not isclose(trial(champ, ids, seeds[0]), lookup[canonical], abs_tol=1e-9):
                        order_mismatches += 1
        # Compare selected 0/1/2/3 slot sample scores against the 3-slot sample leader.
        for k in range(4):
            c = compare(best[1], rows[k][-1][1])
            assert isclose(c["loss_dps"], best[1]-rows[k][-1][1])
            assert isclose(c["loss_pct"]+c["efficiency_pct"], 100)
        fixed = best[0][:1]
        constrained = [row for row in rows[3] if fixed[0] in row[0]]
        assert set(row[0] for row in constrained) == set(loadouts(candidates, 3, fixed, legal))
        assert constrained[0] == best
        summaries.append({"seed_replay": "pass", "fixed_leader_check": "pass",
                          "baseline_positive": baseline > 0})
    p95 = sorted(elapsed)[int(.95 * (len(elapsed) - 1))]
    print(json.dumps({
        "scope": "historical upstream starter fixture / artificial inert target, NOT live TFT",
        "candidate_items": n, "legal_three_slot": len(groups[3]),
        "slot_counts": {k:len(v) for k,v in groups.items()},
        "ordered_counts": {k:len(v) for k,v in ordered_groups.items()},
        "fixed_constraint_checks": fixed_checks, "missing_effect_ids": missing,
        "coverage_by_slot": {k: {"candidates":v["candidates"], "missing_handler_candidates":v["missing_handler_candidates"], "global_optimum_allowed":v["global_optimum_allowed"]} for k,v in coverage.items()},
        "handler_present_items":sum(a.state=="HANDLER_PRESENT" for a in assessments.values()),
        "no_declared_hook_items":sum(a.state=="NO_DECLARED_HOOK" for a in assessments.values()),
        "rejected": n*(n+1)*(n+2)//6-len(groups[3]),
        "fixture_attackers": len(champs), "seeds_per_build": len(seeds), "fixed_seconds": duration,
        "tick_seconds": dt, "trials": len(elapsed), "median_trial_ms": round(median(elapsed)*1000, 3),
        "p95_trial_ms": round(p95*1000, 3), "total_trial_seconds": round(sum(elapsed), 3),
        "max_log_rounding_delta": round(max_log_delta, 8),
        "permutation_checks": order_checked, "permutation_differences": order_mismatches,
        "summary": summaries, "status": "PASS",
    }, sort_keys=True), flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
