"""Audit 16: exhaustive restricted historical four-item pool, NOT live TFT.
Reuse existing engine path; rational timeline and independent resistance
intervals are test oracles only. Every legal candidate must run or fail closed.
"""
from collections import Counter
from dataclasses import replace
from fractions import Fraction as F
from itertools import product
from math import isclose
import json
import sys
from engine.combat import EventKind
from engine.items import ItemRegistry,ItemError
from engine.loader import load_all
from champion_timing_reference import historical
from historical_item_slice import catalog,oracle
from multi_target_slice import independent_adjacent,verify as old_splash
from void_staff_slice import ITEM,ShredClock,SPECS,verify as old_void
from loadout_search import loadouts,rank,compare
from coverage_guard import Assessment
from research_optimizer import research_search

POOL={**catalog(),"void":ITEM}
SINGLE=(((0,3),0.,0.),)
ZERO=tuple((slot,0.,0.) for slot,_,_ in SPECS)

def model(s,ids):
    v=ids.count("void")
    period=s.period/(1+F(15*v,100))
    # Scenario validates the full attack cycle before engine construction.
    return replace(s,period=period,windup=s.windup*period/s.period)

def reference(s,ids,specs,mode="adjacent",explicit=(),prehit=False,*,
              passive_eligible=False,oracle_options=None):
    v=ids.count("void")
    r,j,a=(ids.count(i) for i in ("deathcap","shojin","archangel"))
    trace,end_ap,mana=oracle(model(s,ids),ids,regen_rate=j+a+v,flat_ap=35*v,
        **(oracle_options or {}))
    select=[i for i,(slot,_,_) in enumerate(specs) if i and
            (independent_adjacent(slot,specs[0][0]) if mode=="adjacent" else slot in explicit)]
    deadlines={}
    rows=[]
    def hit(t,i,raw,via):
        eligible=v and (via!="research_passive" or passive_eligible)
        if prehit and eligible:
            deadlines[i]=t+5
        resistance=F(str(specs[i][1 if via=="auto" else 2]))
        if via!="auto" and deadlines.get(i,F(-1))>t:
            resistance*=F(7,10)
        rows.append((t,i,via,raw*100/(100+resistance)))
        if eligible:
            deadlines[i]=t+5
    for t,k,d,_ in sorted(trace,key=lambda e:e[0]):
        if k=="attack_hit":
            hit(t,0,d,"auto")
        elif k=="passive_hit":
            hit(t,0,d,"research_passive")
        elif k=="cast_hit":
            hit(t,0,d,"research_cast")
            # Primary and splash share the same cast snapshot. Preserve the
            # explicit historical coefficient ratio, not a second AP evaluation.
            if not s.active:
                raise ValueError("positive active coefficient required for splash oracle")
            for i in select:
                hit(t,i,d*105/s.active,"research_splash")
    return trace,end_ap,mana,select,deadlines,rows

def verify(data,s,ids,specs,mode="adjacent",explicit=()):
    trace,ap,mana,select,deadlines,want=reference(s,ids,specs,mode,explicit)
    c=ShredClock(data,s,ids,specs,mode,explicit)
    try:
        c.run()
        assert [c.targets.index(t) for t in c.secondaries]==select
        logs=[e for e in c.sim.log.events if e.actor==c.actor.uid]
        actual=[(e.t,e.target,e.detail["via"],e.detail["hp_lost"]) for e in logs if e.kind==EventKind.DAMAGE]
        expected=[(round(float(t),4),c.targets[i].uid,via,float(d)) for t,i,via,d in want]
        assert len(actual)==len(expected),(ids,actual,expected)
        for a,b in zip(actual,expected):
            assert a[:3]==b[:3] and isclose(a[3],b[3],abs_tol=.001),(ids,a,b)
        totals=[1e6-t.current_hp for t in c.targets]
        v=ids.count("void")
        for i,target in enumerate(c.targets):
            assert target.alive
            assert isclose(totals[i],float(sum(d for _,idx,_,d in want if idx==i)),abs_tol=.005),(ids,i)
            active=deadlines.get(i,F(-1))>s.duration
            assert len(target.status_effects)==(v if active else 0)
            assert isclose(target.derived_stats().magic_resist,specs[i][2]*(.7 if active else 1))
        assert isclose(c.actor.current_mana,float(mana),abs_tol=1e-6)
        assert isclose(c.actor.derived_stats().ability_power,float(ap),abs_tol=.0005)
        assert isclose(sum(totals),c.sim.damage_dealt.get(c.actor.uid,0),abs_tol=.005)
        assert [e.t for e in logs if e.kind==EventKind.CAST]==[round(float(t),4) for t,k,_,_ in trace if k=="cast_start"]
        assert not any(e.kind==EventKind.CAST_SKIPPED for e in logs)
        impacts=sum(k=="cast_hit" for _,k,_,_ in trace)
        assert len(c.damage_packets)==impacts*(1+len(select))
        assert len({(p.action,p.index) for p in c.damage_packets})==len(c.damage_packets)
        assert all(totals[i]==0 for i in range(1,len(totals)) if i not in select)
        sec=float(s.duration)
        return {"ids":ids,"primary_damage":totals[0],"splash_damage":sum(totals[1:]),
            "total_damage":sum(totals),"primary_dps":totals[0]/sec,
            "splash_dps":sum(totals[1:])/sec,"total_dps":sum(totals)/sec,
            "targets":totals,"cast_hits":impacts}
    finally:
        c.sim._dispose_native_levels()

def summarize(rows,legal,selected,fixed=()):
    """Rank the evaluated pool under a requested fixed multiset; compare any legal loadout."""
    selected,fixed=tuple(sorted(selected)),tuple(sorted(fixed))
    if selected not in rows or not legal(selected):
        raise ValueError("comparison outside evaluated legal pool")
    if len(fixed)>3 or any(i not in POOL for i in fixed) or not legal(fixed):
        raise ValueError("invalid fixed loadout")
    required=Counter(fixed)
    rankings={}
    for policy in ("EXACT","AT_MOST"):
        subset=tuple(ids for ids in rows if not (required-Counter(ids))
            and (policy=="AT_MOST" or len(ids)==3))
        if not subset:
            raise ValueError("no evaluated legal candidates for constraints")
        for objective in ("primary_dps","total_dps"):
            ordered=rank(subset,(11,),lambda ids,seed:rows[ids][objective])
            leader=rows[ordered[0][0]]
            damage_key=objective.replace("_dps","_damage")
            rankings[policy+":"+objective]={"winner":leader["ids"],"dps":leader[objective],
                "damage":leader[damage_key],"selected":selected,"selected_dps":rows[selected][objective],
                "selected_damage":rows[selected][damage_key],"selected_in_search":selected in subset,
                "runner_up_dps":ordered[1][1] if len(ordered)>1 else None,"candidates":len(ordered),
                "comparison":compare(leader[objective],rows[selected][objective])}
    return rankings

def search(data,seconds,specs,legal,*,selected=("shojin",),fixed=()):
    s=historical(seconds)
    candidates=tuple(ids for k in range(4) for ids in loadouts(POOL,k,(),legal))
    # Independent ordered Cartesian enumeration -> canonical multisets.
    expected={tuple(sorted(ids)) for k in range(4) for ids in product(POOL,repeat=k) if legal(ids)}
    assert set(candidates)==expected and len(candidates)==len(expected)
    assert len(candidates)==35 and sum(len(ids)==3 for ids in candidates)==20
    for ids in candidates:
        model(s,ids)  # Fail before evaluating any candidate if scope is exceeded.
    rows={ids:verify(data,s,ids,specs) for ids in candidates}
    rankings=summarize(rows,legal,selected,fixed)
    # A fixed-slot filter is a subset of the same exhaustive calculation.
    fixed_void=loadouts(POOL,3,("void",),legal)
    assert len(fixed_void)==10 and set(fixed_void)=={ids for ids in candidates if len(ids)==3 and "void" in ids}
    # Explicitly evaluate competing pre-hit shred hypothesis with the independent
    # oracle only, NOT as a second validated engine path or live game rule.
    alternative={}
    for ids in candidates:
        *_,events=reference(s,ids,specs,prehit=True)
        alternative[ids]=(float(sum(d for _,i,_,d in events if i==0)/s.duration),
                          float(sum(d for _,_,_,d in events)/s.duration))
    sensitivity={}
    for k,obj in enumerate(("primary_dps","total_dps")):
        exact=[ids for ids in candidates if len(ids)==3 and not (Counter(fixed)-Counter(ids))]
        a=min(exact,key=lambda ids:(-alternative[ids][k],ids))
        base=rankings["EXACT:"+obj]
        sensitivity[obj]={"alternative_winner":a,"alternative_dps":alternative[a][k],
            "baseline_winner":base["winner"],"winner_changed":a!=base["winner"]}
    return rows,rankings,sensitivity

def main(path):
    data=load_all(path)
    registry=ItemRegistry({**data.items,**{i.id:i for i in POOL.values()}},data.config.max_items_per_unit)
    def legal(ids):
        try:
            registry.validate_loadout(tuple(POOL[i].id for i in ids))
        except ItemError:
            return False
        return True
    result=[]
    evaluated=0
    regressions=0
    for seconds in (10,30):
        for name,specs in (("single_zero",SINGLE),("multi_zero",ZERO),("multi_resists",SPECS)):
            rows,ranks,sensitivity=search(data,seconds,specs,legal)
            evaluated+=len(rows)
            # Direct regression against old three-item path and void-only path.
            for ids,row in rows.items():
                old=None
                if "void" not in ids:
                    old=old_splash(data,historical(seconds),ids,specs)
                elif name=="multi_resists" and len(set(ids))==1:
                    old=old_void(data,seconds,len(ids))
                if old is not None:
                    assert all(isclose(row[k],old[k],abs_tol=.005) for k in ("primary_damage","splash_damage","total_damage")),(ids,name)
                    regressions+=1
            # Arbitrary user comparison, including a legal build outside fixed search.
            constrained=summarize(rows,legal,("shojin","deathcap"),("void",))
            assert constrained["EXACT:primary_dps"]["candidates"]==10
            assert constrained["AT_MOST:total_dps"]["candidates"]==15
            assert all("void" in x["winner"] and not x["selected_in_search"] for x in constrained.values())
            assert all(x["selected"]==("deathcap","shojin") for x in constrained.values())
            single=summarize(rows,legal,(),("void",)*3)
            assert all(x["candidates"]==1 and x["runner_up_dps"] is None for x in single.values())
            result.append({"seconds":seconds,"scenario":name,"rankings":ranks,
                "fixed_void_rankings":constrained,
                "prehit_oracle_sensitivity":sensitivity})
    # Explicit target selection and item order checks, not proof for every ordering.
    ids=("deathcap","shojin","void")
    s=historical(30)
    a=verify(data,s,ids,SPECS,"explicit",((0,0),))
    b=verify(data,s,tuple(reversed(ids)),SPECS,"explicit",((0,0),))
    assert all(isclose(a[k],b[k],abs_tol=.005) for k in ("primary_damage","splash_damage","total_damage"))
    calls=[]
    blocked=research_search(tuple(POOL),3,(),legal,
        {i:Assessment("HANDLER_PRESENT","historical hypothesis") for i in POOL},
        Assessment("UNVERIFIED","historical clock"),(11,),lambda *args:calls.append(args),
        ("shojin",),verified_build=False,complete_catalog=False)
    assert blocked["status"]=="BLOCKED_EVIDENCE" and not calls
    print(json.dumps({"cases":evaluated+regressions+2,"evaluated":evaluated,
        "regressions":regressions,"results":result,"explicit_order_check":True,
        "global_search_blocked":True,"global_expected_optimum_proven":False,
        "product_release_allowed":False,"scope":"historical_four_item_hypothesis_only",
        "status":"PASS"},sort_keys=True))

if __name__=="__main__":
    main(sys.argv[1])
