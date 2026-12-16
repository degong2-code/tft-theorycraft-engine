"""Mechanism coverage preflight, not an item effect engine.

Names, recipes and requirement labels are inventory evidence, not verified
19.2 numeric combat data. Old source presence, upstream hook presence, exact
research parity and live verification are separate axes.
"""
from collections import Counter,defaultdict
from itertools import combinations_with_replacement
from pathlib import Path
import json
import sys
from engine import effects
from coverage_guard import Assessment
from research_optimizer import research_search
from loadout_search import loadouts

def read_catalog(path):
    raw=json.loads(Path(path).read_text())
    if raw.get("schema_version")!=1 or raw.get("scope")!="set19_2_public_catalog_candidate_not_live_verified":
        raise ValueError("unsupported catalog scope")
    components=raw["components"]
    if len(components)!=8 or len(set(components.values()))!=8:
        raise ValueError("expected eight distinct normal components")
    items=raw["items"]
    expected=set(combinations_with_replacement(sorted(components),2))
    actual=[]
    for id,row in items.items():
        if not id.startswith("DA_") or set(row)!={"name","recipe","requirements","historical_19_1c","upstream_set18","runtime","slot_cost"}:
            raise ValueError("invalid item record")
        pair=tuple(row["recipe"])
        actual.append(pair)
        requirements=row["requirements"]
        if not requirements or requirements[0]!="static_stats" or len(requirements)!=len(set(requirements)):
            raise ValueError("missing or duplicate requirement")
        if row["historical_19_1c"] not in ("record_present","record_missing") or row["runtime"] not in ("HISTORICAL_PARITY","UNINTEGRATED"):
            raise ValueError("unknown evidence state")
        if row["upstream_set18"]["id"]!=id or not row["upstream_set18"]["hook"]:
            raise ValueError("upstream identity mismatch")
        if type(row["slot_cost"]) is not int or row["slot_cost"] not in (1,3):
            raise ValueError("invalid slot contract")
        if (row["slot_cost"]==3)!=("slot_reservation" in requirements):
            raise ValueError("slot reservation mismatch")
    if len(actual)!=36 or len(set(actual))!=36 or set(actual)!=expected:
        raise ValueError("recipe inventory incomplete or duplicate")
    return raw

def main():
    root=Path(__file__).parent
    raw=read_catalog(root/"normal_item_coverage.json")
    items=raw["items"]
    current=json.loads((root/"mechanism_catalog.json").read_text())
    parity={r["id"] for r in current["items"].values()}
    assert parity=={i for i,r in items.items() if r["runtime"]=="HISTORICAL_PARITY"}
    hist={i for i,r in items.items() if r["historical_19_1c"]=="record_present"}
    missing=set(items)-hist
    assert len(hist)==24 and len(missing)==12
    hooks={i:effects.is_implemented(r["upstream_set18"]["hook"]) for i,r in items.items()}
    # A registered function is NOT a verified patch-specific implementation.
    assessments={i:Assessment("HISTORICAL_PARITY" if i in parity else
        ("HANDLER_PRESENT" if hooks[i] else "MISSING_HANDLER"),
        "research only, live rules not verified") for i in items}
    owners=defaultdict(set)
    for i,r in items.items():
        for requirement in r["requirements"]:
            owners[requirement].add(i)
    # A mechanism demonstrated for a restricted case is not universal support.
    demonstrated={req for i in parity for req in items[i]["requirements"]}
    uncovered={req:sorted(ids) for req,ids in owners.items() if req not in demonstrated}
    priorities=sorted(uncovered,key=lambda req:(-len(uncovered[req]),req))
    # Illustrative shape check; not certified in-game legality. Thief's Gloves
    # uses all slots, but actual random roll policy is unresolved.
    def cost(i):
        return items[i]["slot_cost"]
    def legal(ids):
        return sum(cost(i) for i in ids)<=3
    ordinary=tuple(sorted(items))
    candidates=tuple(ids for k in range(4) for ids in loadouts(ordinary,k,(),legal,slot_cost=cost))
    by_slots=Counter(sum(items[i]["slot_cost"] for i in ids) for ids in candidates)
    assert by_slots=={0:1,1:35,2:630,3:7771}
    calls=[]
    def evaluate(ids,seed):
        calls.append((ids,seed))
        raise AssertionError("unverified whole-pool evaluation")
    result=research_search(ordinary,3,(),legal,assessments,
        Assessment("UNVERIFIED","19.2 live/build/profile missing"),(1,),evaluate,
        ("DA_RedBuff",),verified_build=False,complete_catalog=False,at_most=True,slot_cost=cost)
    assert result["status"]=="BLOCKED_EVIDENCE" and not calls
    assert result["search_coverage"]["candidates"]==8437
    exact=research_search(ordinary,3,(),legal,assessments,Assessment("UNVERIFIED","19.2"),
        (1,),evaluate,("DA_ThiefsGloves",),slot_cost=cost)
    assert exact["status"]=="BLOCKED_EVIDENCE" and not calls
    assert exact["search_coverage"]["candidates"]==7771
    assert ("DA_ThiefsGloves",) in loadouts(ordinary,3,(),legal,slot_cost=cost)
    # Inject catalog defects and prove validator fails closed.
    import tempfile,copy
    defects=[]
    a=copy.deepcopy(raw);a["items"].pop("DA_ThiefsGloves");defects.append(a)
    a=copy.deepcopy(raw);a["items"]["DA_RedBuff"]["recipe"]=["R","R"];defects.append(a)
    a=copy.deepcopy(raw);a["items"]["DA_ThiefsGloves"]["slot_cost"]=1;defects.append(a)
    a=copy.deepcopy(raw);a["items"]["DA_RedBuff"]["runtime"]="VERIFIED";defects.append(a)
    for defect in defects:
        with tempfile.NamedTemporaryFile(mode="w",suffix=".json") as f:
            json.dump(defect,f);f.flush()
            try:
                read_catalog(f.name)
            except ValueError:
                pass
            else:
                raise AssertionError("bad inventory accepted")
    print(json.dumps({"cases":8,"status":"PASS","catalog_candidates":len(items),
        "historical_source_present":len(hist),"historical_missing_ids":sorted(missing),
        "registered_upstream_hooks":sum(hooks.values()),"missing_upstream_hooks":sorted(i for i,v in hooks.items() if not v),
        "historical_parity":len(parity),"live_verified":0,"distinct_requirements":len(owners),
        "demonstrated_requirements":sorted(demonstrated),"unintegrated_requirement_counts":{k:len(uncovered[k]) for k in priorities},
        "slot_shape_counts":dict(by_slots),"evaluated":len(calls),"preflight":result["status"],
        "product_release_allowed":False,"global_search_blocked":True},sort_keys=True))

if __name__=="__main__":
    main()
