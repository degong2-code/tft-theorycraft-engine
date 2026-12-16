"""Audit30: admit historical crit/mana/Precision rows into existing replay.

No per-item effect implementation. Restricted independent Bernoulli, constant
stats, zero base crit fixture, no target death and no regen. Full candidate
admission happens before replay; overcap and unsupported rule families block.
"""
from fractions import Fraction as F
from dataclasses import replace
from collections import Counter
from math import isclose
from itertools import permutations
import json,sys
from engine.loader import load_all
from probability_slice import S,native,oracle,enumerate_paths,aggregates
from mapping_slice import read

def f(x):return F(str(x))
STATS={"attack_damage_pct","ability_power","attack_speed_pct","crit_chance","health"}
RULES={"precision","attack_mana"}

def prepare(ids,rows,defs,s):
    if len(ids)>3 or any(i not in rows for i in ids):
        raise ValueError("unknown item or slot count")
    selected=[rows[i] for i in ids]
    if any(set(r["stats"])-STATS or any(x["kind"] not in RULES for x in r["rules"]) for r in selected):
        raise ValueError("unsupported probability rule/stat")
    def stat(k):return sum((f(r["stats"].get(k,0)) for r in selected),F(0))
    rules=[x for r in selected for x in r["rules"]]
    p=stat("crit_chance")
    if p>1:
        raise ValueError("overcap unresolved")
    copies=sum(x["kind"]=="precision" for x in rules)
    if any(f(x["extra_crit_damage"])!=F(1,10) for x in rules if x["kind"]=="precision"):
        raise ValueError("unsupported precision factor")
    normal=sum(f(x["normal"]) for x in rules if x["kind"]=="attack_mana")
    critical=sum(f(x["critical"]) for x in rules if x["kind"]=="attack_mana")
    ad=1+stat("attack_damage_pct");ap=1+stat("ability_power")/100;speed=1+stat("attack_speed_pct")
    if s.windup/speed+s.flight>s.period/speed:
        raise ValueError("overlap not admitted")
    return p,copies,normal,critical,ad,ap,speed

def compare(data,s,ids,rows,defs):
    p,copies,normal,critical,ad,ap,speed=prepare(ids,rows,defs,s)
    a,n=enumerate_paths(lambda bits:native(data,s,p,copies,normal,critical,bits,F(100),equipped=(defs,ids)),p)
    b,o=enumerate_paths(lambda bits:oracle(s,p,copies,normal,critical,bits,F(100),ad_factor=ad,ap_factor=ap,as_factor=speed),p)
    assert set(a)==set(b)
    for key,(mass,(damage,casts,mana,loss)) in a.items():
        em,(ed,ec,er,el)=b[key]
        assert mass==em and casts==ec and mana==er and len(damage)==len(ed),(ids,key)
        for x,y in zip(damage,ed):
            assert x[:3]==y[:3] and isclose(x[3],y[3],abs_tol=.003,rel_tol=0),(ids,key,x,y)
        assert all(isclose(x,y,abs_tol=.005,rel_tol=0) for x,y in zip(loss,el)),(ids,key,loss,el)
    # Exact rational branch weights; oracle damage not native rounding drives reported mean.
    return {"ids":ids,"crit_probability":str(p),"native_attempts":n,"oracle_attempts":o,
            **aggregates(b,s)}

def main(path):
    data=load_all(path)
    _,rows,defs,_,_,_=read()
    pool=("DA_InfinityEdge","DA_JeweledGauntlet","DA_NashorsTooth")
    s=replace(S,duration=F(13,5),mana_cost=13)
    ids=[(),*((x,) for x in pool),*((a,b) for a in pool for b in pool)]
    ids+=list(permutations(pool))
    results=[compare(data,s,x,rows,defs) for x in ids]
    assert len(results)==19
    # Exact path results must not depend on ordering in this restricted model.
    groups={}
    for r in results:
        key=tuple(sorted(r["ids"]))
        value=(r["expected_primary_dps"],r["expected_total_dps"],r["cast_start_distribution"])
        assert key not in groups or groups[key]==value
        groups[key]=value
    rejected=0
    for x in ((pool[0],)*3,("DA_LastWhisper",),("DA_KrakensFury",),("DA_StrikersFlail",),("DA_BlueBuff",),("DA_GiantSlayer",)):
        try:prepare(x,rows,defs,s)
        except ValueError:rejected+=1
        else:raise AssertionError("unsupported loadout admitted")
    print(json.dumps({"cases":sum(r["native_attempts"]+r["oracle_attempts"] for r in results)+rejected,
        "loadout_profiles":len(results),"terminal_paths":sum(r["terminal_paths"] for r in results),
        "rejected":rejected,"results":results,"status":"PASS","global_search_blocked":True,
        "product_release_allowed":False,"live_verified":0,
        "scope":"historical_mapped_crit_items_synthetic_short_fixed_stat_profile"},sort_keys=True))
if __name__=="__main__":main(sys.argv[1])
