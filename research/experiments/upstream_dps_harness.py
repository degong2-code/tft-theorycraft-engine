"""Independent adapter feasibility audit; uses upstream historical test fixtures only.

Not a Set 19 simulator or item recommendation. Execute against the pinned MIT
engine in an isolated container. Reports aggregates, not upstream fixture values.
"""
from dataclasses import replace
from itertools import combinations_with_replacement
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
    legal = []
    rejected = 0
    for ids in combinations_with_replacement(candidates, 3):
        try:
            registry.validate_loadout(ids)
        except ItemError:
            rejected += 1
        else:
            legal.append(ids)
    n = len(candidates)
    assert len(legal) + rejected == n * (n + 1) * (n + 2) // 6
    assert len(set(legal)) == len(legal)
    assert legal and rejected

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
        baseline = mean(trial(champ, (), seed) for seed in seeds)
        results = {ids: [trial(champ, ids, seed) for seed in seeds] for ids in legal}
        ranked = sorted(results, key=lambda ids: (-mean(results[ids]), ids))
        best = ranked[0]
        best_dps = mean(results[best])
        assert best_dps >= baseline > 0
        # Exact seed replay; no claim that three seeds identify expected optimum.
        assert isclose(trial(champ, best, seeds[0]), results[best][0], abs_tol=1e-10)
        for ids in legal:
            if ids != ids[::-1]:
                order_checked += 1
                if not isclose(trial(champ, ids[::-1], seeds[0]), results[ids][0], abs_tol=1e-9):
                    order_mismatches += 1
        summaries.append({
            "baseline_positive": baseline > 0,
            "best_sample_over_baseline": round(best_dps / baseline, 6),
            "top_two_sample_gap_pct": round(100 * (best_dps - mean(results[ranked[1]])) / best_dps, 6),
            "seed_replay": "pass",
        })
    p95 = sorted(elapsed)[int(.95 * (len(elapsed) - 1))]
    print(json.dumps({
        "scope": "historical upstream starter fixture / artificial inert target, NOT live TFT",
        "candidate_items": n, "legal_three_slot": len(legal), "rejected": rejected,
        "fixture_attackers": len(champs), "seeds_per_build": len(seeds), "fixed_seconds": duration,
        "tick_seconds": dt, "trials": len(elapsed), "median_trial_ms": round(median(elapsed)*1000, 3),
        "p95_trial_ms": round(p95*1000, 3), "total_trial_seconds": round(sum(elapsed), 3),
        "max_log_rounding_delta": round(max_log_delta, 8),
        "reverse_order_checks": order_checked, "reverse_order_differences": order_mismatches,
        "summary": summaries, "status": "PASS",
    }, sort_keys=True), flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
