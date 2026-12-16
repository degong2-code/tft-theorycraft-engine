"""Audit29: batch data registration; no item-specific effect execution.

All 36 inventory candidates reconciled. Only a restricted fixed-cadence,
noncritical role/profile subset enters the independent multiplier oracle.
Compile-only rows remain explicitly blocked from this evaluator.
"""
from pathlib import Path
from collections import Counter
from dataclasses import replace
from fractions import Fraction as F
from itertools import product
import json,sys
from engine.loader import load_all
from mechanism_slice import compile_item
from mechanism_coverage import read_catalog
from stat_multiplier_slice import verify
from probability_slice import S
from loadout_search import loadouts

ROOT=Path(__file__).parent
def read():
    inventory=read_catalog(ROOT/"normal_item_coverage.json")["items"]
    mapping=json.loads((ROOT/"historical_item_mapping.json").read_text())
    old=json.loads((ROOT/"mechanism_catalog.json").read_text())["items"]
    assert mapping["schema_version"]==1 and mapping["scope"]=="historical_19_1c_mapping_not_live_verified"
    items=mapping["items"]
    assert set(items)==set(inventory)
    rows={};defs={};fixed={}
    for k,r in items.items():
        state=r["scope"]
        if state=="EXISTING_HISTORICAL_PARITY":
            assert old[r["catalog_key"]]["id"]==k and inventory[k]["runtime"]=="HISTORICAL_PARITY"
        elif state in ("FIXED_PROFILE_CANDIDATE","COMPILE_ONLY"):
            assert inventory[k]["historical_19_1c"]=="record_present" and r["source_fields"] and r["uncertainty"]
            row=r["record"]
            assert row["id"]==k
            defs[k]=compile_item(row);rows[k]=row
            if state=="FIXED_PROFILE_CANDIDATE":fixed[k]=row
        elif state in ("SOURCE_MISSING","RULE_GAP"):
            assert "record" not in r and r["blockers"]
            assert (inventory[k]["historical_19_1c"]=="record_missing")== (state=="SOURCE_MISSING")
        else:raise ValueError("unknown mapping scope")
    counts=Counter(r["scope"] for r in items.values())
    assert counts=={"EXISTING_HISTORICAL_PARITY":7,"FIXED_PROFILE_CANDIDATE":3,"COMPILE_ONLY":7,"RULE_GAP":7,"SOURCE_MISSING":12}
    return items,rows,defs,fixed,old,counts

def main(path):
    items,rows,defs,fixed,old,counts=read()
    data=load_all(path)
    # Use existing proven constant-stat oracle with input records, not new
    # per-item code. Keep the fixture profile separate from real champions.
    fixed_defs={k:defs[k] for k in fixed}
    selected=tuple(sorted(fixed))
    cases=tuple(ids for k in range(4) for ids in loadouts(selected,k,(),lambda _:True,ordered=True))
    assert len(cases)==40
    # Existing two compatible records also exercised in mixed regression.
    for key in ("deathcap","shojin"):
        row=old[key]
        fixed[row["id"]]=row;fixed_defs[row["id"]]=compile_item(row)
    extra=tuple((a,b,c) for a,b,c in ((selected[0],"DA_RabadonsDeathcap","DA_SpearOfShojin"),
        (selected[1],"DA_SpearOfShojin","DA_RabadonsDeathcap"),(selected[2],"DA_RabadonsDeathcap","DA_SpearOfShojin")))
    cases+=extra
    def evaluate(ids,role):
        if any(i not in fixed_defs for i in ids):
            raise ValueError("unverified mapping cannot enter this evaluator")
        return verify(data,replace(S,mana_cost=23),ids,rows_by_id=fixed,definitions=fixed_defs,actor_role=role)
    results=[]
    for role in ("Tank","Marksman"):
        for ids in cases:results.append({"role":role,**evaluate(ids,role)})
    assert len(results)==86
    rejected=0
    for k,r in items.items():
        if r["scope"] not in ("FIXED_PROFILE_CANDIDATE","EXISTING_HISTORICAL_PARITY"):
            try:evaluate((k,),"Marksman")
            except ValueError:rejected+=1
            else:raise AssertionError("blocked candidate evaluated")
    assert rejected==26
    # Independently check normalized field anchors and historical/live separation.
    assert rows["DA_AdaptiveHelm"]["rules"][1]["matching"]["armor"]==30
    assert rows["DA_NashorsTooth"]["stats"]["attack_speed_pct"]==.1
    # No live optimum from this subset; preserve full inventory gate.
    print(json.dumps({"cases":len(results)+rejected+len(defs),"status":"PASS","global_search_blocked":True,
        "product_release_allowed":False,"scope":"historical_data_registration_fixed_synthetic_profile",
        "inventory_count":len(items),"mapping_counts":dict(counts),"compiled":len(defs),
        "fixed_profile_cases":len(results),"rejected":rejected,"live_verified":0,
        "examples":[x for x in results if len(x["ids"])<=1 or tuple(x["ids"])==tuple(selected)]},sort_keys=True))
if __name__=="__main__":main(sys.argv[1])
