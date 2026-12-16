"""Audit21: full seven-item ordered search and independent progress sensitivity.

Reuse the actual native projectile engine, existing finite-HP oracle and
loadout enumerator. Progress alternative is an oracle, NOT an engine port or
verified TFT rule. No candidate prefiltering by single-item score.
"""
from collections import defaultdict
from fractions import Fraction as F
from itertools import permutations
from math import isclose
import json
import sys
from engine.loader import load_all
from engine.items import ItemRegistry,ItemError
from champion_timing_reference import historical
from burn_slice import reference,FiniteHealthBoundary
from projectile_slice import DEFS,SPECS,HP,checked,timeline,phase_end,speed
from loadout_search import loadouts,compare

SELECTED=("guinsoo","red","void")

def progress_model(s,ids):
    return timeline(s,ids,progress=True)

def evaluate(s,ids,model):
    _,totals,*_=reference(s,ids,SPECS,HP,trace_model=model)
    return totals[0]/s.duration,sum(totals)/s.duration

def group(orders):
    return sorted({tuple(sorted(ids)) for ids in orders})

def rank(values,candidates,i):
    best=max(values[ids][i] for ids in candidates)
    ties=tuple(sorted(ids for ids in candidates if values[ids][i]==best))
    distinct=sorted({values[ids][i] for ids in candidates},reverse=True)
    selected=values[SELECTED][i]
    return {"leader":ties[0],"ties":ties,"multiset_ties":group(ties),
        "dps":float(best),"damage":None,"selected_dps":float(selected),
        "gap_to_next_distinct":float(best-distinct[1]) if len(distinct)>1 else None,
        "comparison":compare(float(best),float(selected)),
        "selected_in_search":SELECTED in candidates}

def main(path):
    data=load_all(path)
    registry=ItemRegistry({**data.items,**{i.id:i for i in DEFS.values()}},data.config.max_items_per_unit)
    def legal(ids):
        try:
            registry.validate_loadout(tuple(DEFS[i].id for i in ids))
        except ItemError:
            return False
        return True
    multisets=tuple(ids for k in range(4) for ids in loadouts(DEFS,k,(),legal))
    orders=tuple(ids for k in range(4) for ids in loadouts(DEFS,k,(),legal,ordered=True))
    assert [sum(len(ids)==k for ids in multisets) for k in range(4)]==[1,7,28,84]
    assert [sum(len(ids)==k for ids in orders) for k in range(4)]==[1,7,49,343]
    assert len(orders)==len(set(orders))==400
    assert set(orders)=={o for ids in multisets for o in permutations(ids)}
    assert SELECTED in orders
    # A hand-computed phase spanning the first stack: .5s * .77 = .385
    # cycles, remaining .115 at .819 attacks/s.
    s=historical(10)
    assert phase_end(s,("guinsoo",),F(1,2),F(1,2))==1+F(115,819)
    assert phase_end(s,("guinsoo",),F(1),F(0))==1
    assert phase_end(s,(),F(1,2),F(1))==F(1,2)+s.period
    results=[]
    oracle_cases=engine_cases=0
    for sec in (10,30):
        s=historical(sec)
        matrix={}
        for name,model in (("baseline",timeline),("progress",progress_model)):
            # Preflight every ordered candidate before executing a single engine.
            matrix[name]={ids:evaluate(s,ids,model) for ids in orders}
            oracle_cases+=len(orders)
        baseline,alternative=matrix["baseline"],matrix["progress"]
        for ids in orders:
            if "guinsoo" not in ids:
                assert baseline[ids]==alternative[ids]
        actual={}
        for ids in orders:
            row=checked(data,s,ids)
            assert isclose(row["primary_dps"],float(baseline[ids][0]),rel_tol=0,abs_tol=.005/sec)
            assert isclose(row["total_dps"],float(baseline[ids][1]),rel_tol=0,abs_tol=.005/sec)
            actual[ids]=row
            engine_cases+=1
        scopes={"EXACT":tuple(ids for ids in orders if len(ids)==3),"AT_MOST":orders,
                "FIXED_GUINSOO_EXACT":tuple(ids for ids in orders if len(ids)==3 and "guinsoo" in ids)}
        assert len(scopes["FIXED_GUINSOO_EXACT"])==127
        assert len(group(scopes["FIXED_GUINSOO_EXACT"]))==28
        ranks={}
        for scope,candidates in scopes.items():
            for i,obj in enumerate(("primary","total")):
                a=rank(baseline,candidates,i); b=rank(alternative,candidates,i)
                a["damage"]=a["dps"]*sec;b["damage"]=b["dps"]*sec
                ranks[scope+":"+obj]={"baseline":a,"progress":b,
                    "winner_multisets_changed":a["multiset_ties"]!=b["multiset_ties"],
                    "baseline_pick_progress_loss_pct":compare(b["dps"],float(alternative[a["leader"]][i]))["loss_pct"]}
        by_group=defaultdict(list)
        for ids in orders:
            by_group[tuple(sorted(ids))].append(ids)
        changed_groups=sum(any(baseline[o]!=alternative[o] for o in os) for os in by_group.values())
        spreads={name:sum(len({values[o][1] for o in os})>1 for os in by_group.values())
                 for name,values in matrix.items()}
        max_delta=max(orders,key=lambda ids:abs(alternative[ids][1]-baseline[ids][1]))
        results.append({"seconds":sec,"multisets":len(multisets),"orders":len(orders),
            "engine_max_in_flight":max(row["max_in_flight"] for row in actual.values()),
            "changed_multisets":changed_groups,"order_sensitive_multisets":spreads,
            "largest_total_delta":{"ids":max_delta,"baseline":float(baseline[max_delta][1]),
                "progress":float(alternative[max_delta][1])},
            "ranks":ranks,"selected_engine":actual[SELECTED]})
    print(json.dumps({"cases":oracle_cases+engine_cases+3,"oracle_cases":oracle_cases,
        "engine_cases":engine_cases,"results":results,"global_search_blocked":True,
        "product_release_allowed":False,"scope":"seven_item_historical_snapshot_engine_progress_oracle_only",
        "status":"PASS"},sort_keys=True))

if __name__=="__main__":
    main(sys.argv[1])
