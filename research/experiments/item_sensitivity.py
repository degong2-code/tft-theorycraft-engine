"""Audit 17: exact rational scenario sensitivity, not a live uncertainty bound.

One-at-a-time and two explicit joint stress cases. Reuse Audit 16 reference
and actual engine verification. No averaging over unweighted hypotheses.
"""
from dataclasses import dataclass,replace
from fractions import Fraction as F
from math import isclose
import json
import sys
from engine.loader import load_all
from engine.items import ItemRegistry,ItemError
from champion_timing_reference import historical
from mixed_item_slice import POOL,SINGLE,ZERO,SPECS,model,reference,verify
from loadout_search import loadouts

@dataclass(frozen=True)
class Variant:
    name: str
    timing: tuple=()
    oracle: tuple=()
    prehit: bool=False
    passive_eligible: bool=False
    engine_check: bool=False

# Evidence-inspired values and deliberately illustrative stress assumptions.
# No probabilities or assertion that these span the true game.
VARIANTS=(
    Variant("baseline",engine_check=True),
    Variant("shred_before_damage",prehit=True),
    Variant("passive_refresh",passive_eligible=True),
    Variant("deathcap_compound",oracle=(("compound_ap",True),)),
    Variant("regen_1s",oracle=(("regen_interval",F(1)),)),
    Variant("regen_during_lock",oracle=(("regen_during_lock",True),)),
    Variant("discard_overflow",oracle=(("discard_overflow",True),)),
    Variant("cast_start_ap",oracle=(("cast_start_ap",True),)),
    Variant("launch_passive_ap",oracle=(("launch_ap",True),)),
    Variant("recovery_zero",timing=(("recovery",F(0)),),engine_check=True),
    Variant("mana_lock_078",timing=(("mana_lock",F(".78")),),engine_check=True),
    Variant("cast_action_5_6",timing=(("cast_action",F(5,6)),),engine_check=True),
    Variant("impact_04",timing=(("cast_effect_delay",F(".4")),),engine_check=True),
    Variant("flight_027",timing=(("flight",F(".27")),),engine_check=True),
    Variant("joint_resource",oracle=(("regen_interval",F(1)),("discard_overflow",True))),
    Variant("joint_snapshot_shred",oracle=(("compound_ap",True),("cast_start_ap",True),
        ("launch_ap",True)),prehit=True),
)

def evaluate(s,ids,specs,v):
    sc=replace(s,**dict(v.timing))
    trace,_,_,_,_,events=reference(sc,ids,specs,prehit=v.prehit,
        passive_eligible=v.passive_eligible,oracle_options=dict(v.oracle))
    primary=sum((d for _,i,_,d in events if i==0),F(0))/sc.duration
    total=sum((d for _,_,_,d in events),F(0))/sc.duration
    assert 0<=primary<=total
    return primary,total,sum(k=="cast_hit" for _,k,_,_ in trace)

def rank_exact(values):
    best=max(values.values())
    winners=tuple(sorted(ids for ids,x in values.items() if x==best))
    return winners,best

def summarize(matrix,candidates,objective):
    values={name:{ids:rows[ids][objective] for ids in candidates} for name,rows in matrix.items()}
    leaders={name:rank_exact(rows) for name,rows in values.items()}
    base=values["baseline"]
    base_winners,base_best=leaders["baseline"]
    # Treat ties as sets, not arbitrary lexicographic winners.
    common=set(base_winners)
    possible=set()
    for winners,_ in leaders.values():
        common.intersection_update(winners)
        possible.update(winners)
    regrets={ids:max((F(0) if best==0 else (best-values[name][ids])/best)
                    for name,(_,best) in leaders.items()) for ids in candidates}
    robust_regret=min(regrets.values())
    minimax=tuple(sorted(ids for ids,x in regrets.items() if x==robust_regret))
    # Numeric envelope is over tested hypotheses only, not a confidence interval.
    baseline_pick=base_winners[0]
    details={}
    for name,(winners,best) in leaders.items():
        d=values[name][baseline_pick]
        details[name]={"winners":winners,"dps":float(best),
            "baseline_pick_dps":float(d),"baseline_pick_regret_pct":float(100*(best-d)/best) if best else None,
            "baseline_winner_set_changed":winners!=base_winners,
            "baseline_winners_all_lost":not bool(set(winners)&set(base_winners))}
    sorted_base=sorted(base.values(),reverse=True)
    return {"baseline_winners":base_winners,"baseline_dps":float(base_best),
        "baseline_gap":float(sorted_base[0]-sorted_base[1]) if len(sorted_base)>1 else None,
        "possible_winners":sorted(possible),"common_winners":sorted(common),
        "changed_variants":sum(d["baseline_winner_set_changed"] for d in details.values()),
        "minimax_regret_candidates":minimax,"minimax_regret_pct":float(100*robust_regret),
        "baseline_pick_worst_regret_pct":float(100*regrets[baseline_pick]),
        "baseline_pick_dps_range":[float(min(rows[baseline_pick] for rows in values.values())),
                                   float(max(rows[baseline_pick] for rows in values.values()))],
        "variants":details,"scope":"tested_hypotheses_only"}

def main(path):
    data=load_all(path)
    registry=ItemRegistry({**data.items,**{i.id:i for i in POOL.values()}},data.config.max_items_per_unit)
    def legal(ids):
        try:
            registry.validate_loadout(tuple(POOL[i].id for i in ids))
        except ItemError:
            return False
        return True
    pool=tuple(ids for k in range(4) for ids in loadouts(POOL,k,(),legal))
    exact=tuple(ids for ids in pool if len(ids)==3)
    assert len(pool)==35 and len(exact)==20
    oracle_cases=engine_cases=0
    results=[]
    for seconds in (10,30):
        for name,specs in (("single_zero",SINGLE),("multi_zero",ZERO),("multi_resists",SPECS)):
            s=historical(seconds)
            matrix={}
            for v in VARIANTS:
                sc=replace(s,**dict(v.timing))
                for ids in pool:
                    model(sc,ids)  # preflight all candidates, never silently omit
                rows={}
                for ids in pool:
                    row=evaluate(s,ids,specs,v)
                    rows[ids]=row
                    oracle_cases+=1
                    if v.engine_check:
                        actual=verify(data,sc,ids,specs)
                        assert isclose(float(row[0]),actual["primary_dps"],abs_tol=.005/seconds)
                        assert isclose(float(row[1]),actual["total_dps"],abs_tol=.005/seconds)
                        assert row[2]==actual["cast_hits"]
                        engine_cases+=1
                matrix[v.name]=rows
            # Passive refresh is redundant when every auto applies shred first
            # at the same timestamp; not a claim about other champions.
            assert matrix["passive_refresh"]==matrix["baseline"]
            if name!="multi_resists":
                assert matrix["shred_before_damage"]==matrix["baseline"]
            results.append({"seconds":seconds,"scenario":name,"rankings":{
                policy+":"+obj:summarize(matrix,candidates,i)
                for policy,candidates in (("EXACT",exact),("AT_MOST",pool))
                for i,obj in enumerate(("primary","total"))}})
    # Explicit checks: ties preserved, zero optimum defined, exact rational rank.
    tie=(("a",),("b",))
    a,b=tie
    t=summarize({"baseline":{a:(F(0),),b:(F(0),)},
                 "alternative":{a:(F(1),),b:(F(1),)}},tie,0)
    assert len(t["common_winners"])==2 and t["minimax_regret_pct"]==0
    assert t["variants"]["baseline"]["baseline_pick_regret_pct"] is None
    print(json.dumps({"cases":oracle_cases+engine_cases,"oracle_cases":oracle_cases,
        "engine_cases":engine_cases,"variant_names":[v.name for v in VARIANTS],
        "engine_variants":[v.name for v in VARIANTS if v.engine_check],
        "results":results,"global_search_blocked":True,"global_expected_optimum_proven":False,
        "product_release_allowed":False,"status":"PASS","scope":"historical_sensitivity_not_game_verified"},
        sort_keys=True))

if __name__=="__main__":
    main(sys.argv[1])
