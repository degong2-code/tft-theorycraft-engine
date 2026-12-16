"""Audit 19: six historical items, explicit order and overlap gates.

No claim about live game ordering, amp of burns, or equal-strength source
priority. Baseline search cannot silently omit unsupported legal candidates.
"""
from dataclasses import replace
from fractions import Fraction as F
from itertools import permutations
from math import isclose
import json
import sys
from engine.loader import load_all
from engine.items import ItemRegistry,ItemError
from engine.combat import EventKind
from champion_timing_reference import historical
from burn_slice import POOL,SPECS,BurnClock,timing,verify,reference,FiniteHealthBoundary,BURN_LABELS
from loadout_search import loadouts,compare

# Intentionally high, explicitly finite HP, not ordinary live target values.
HP=(20000,12000,16000,1000)

def search(data,s,pool,legal):
    candidates=tuple(ids for k in range(4) for ids in loadouts(pool,k,(),legal))
    invalid=[]
    for ids in candidates:
        try:
            timing(s,ids)
        except ValueError:
            invalid.append(ids)
    if invalid:
        return {"status":"BLOCKED_TIMING","candidates":len(candidates),
            "unsupported":invalid,"evaluated":0}
    # Ordered dispatch can alter mixed burn duration and attribution.
    # Explore every unique ordering, even when damage turns out invariant.
    orders=tuple(order for ids in candidates for order in sorted(set(permutations(ids))))
    exact={}
    for ids in orders:
        try:
            _,totals,*_=reference(s,ids,SPECS,HP)
            exact[ids]={"primary_dps":totals[0]/s.duration,"total_dps":sum(totals)/s.duration}
        except FiniteHealthBoundary:
            return {"status":"BLOCKED_FINITE_HEALTH","candidates":len(candidates),
                "first_unsupported":ids,"evaluated":0}
    rows={ids:verify(data,s,ids,SPECS,HP) for ids in orders}
    ranks={}
    for policy in ("EXACT","AT_MOST"):
        subset=[r for ids,r in rows.items() if policy=="AT_MOST" or len(ids)==3]
        for obj in ("primary_dps","total_dps"):
            ordered=sorted(subset,key=lambda r:(-exact[r["ids"]][obj],r["ids"]))
            best=ordered[0]
            value=exact[best["ids"]][obj]
            tied=[r["ids"] for r in ordered if exact[r["ids"]][obj]==value]
            selected=exact[("morello",)][obj]
            ranks[policy+":"+obj]={"leader":best["ids"],"dps":float(value),
                "engine_dps":best[obj],"equivalent_orders":tied,"selected_dps":float(selected),
                "comparison":compare(float(value),float(selected))}
    order_sensitive=[]
    for ids in candidates:
        rs=[exact[o]["total_dps"] for o in set(permutations(ids))]
        spread=max(rs)-min(rs)
        if spread>0:
            order_sensitive.append({"ids":ids,"total_dps_spread":float(spread)})
    return {"status":"PASS","candidates":len(candidates),"evaluated":len(rows),
        "ranks":ranks,"order_sensitive":order_sensitive}

def boundary(data,ids):
    c=BurnClock(data,historical(15),ids,SPECS,(1000,2000,3000,1000),allow_boundary_death=True)
    try:
        a,b=c.targets[:2]
        n=ids.count("red")
        amp=1+.03*n
        c.spell_packet(a,100,"research_cast")
        assert isclose(a.current_hp,1000-50*amp)
        c.advance(F(1,2))
        c.spell_packet(a,100,"research_cast")
        c.spell_packet(b,100,"research_splash")
        c.advance(F(1))
        assert isclose(a.current_hp,1000-110*amp)
        c.advance(F(3,2))
        assert isclose(b.current_hp,2000-70*amp)
        last=next(i for i in reversed(ids) if i in BURN_LABELS)
        duration=5 if last=="red" else 10
        c.advance(F(11,2))
        if last=="red":
            assert not c.sim.burns
            assert isclose(a.healing_reduction,.33 if "morello" in ids else 0)
        else:
            assert len(c.sim.burns)==2
        c.advance(F(21,2))
        assert not c.sim.burns and a.healing_reduction==b.healing_reduction==0
        hits=[e for e in c.sim.log.events if e.kind==EventKind.DAMAGE and e.detail["via"] in BURN_LABELS.values()]
        assert len(hits)==2*duration
        assert all(e.detail["via"]==BURN_LABELS[last] and e.actor==c.actor.uid for e in hits)
        assert isclose(sum(e.detail["hp_lost"] for e in hits),30*duration*amp)
        return {"ids":ids,"owner_label":BURN_LABELS[last],"ticks":len(hits),
            "total_burn":sum(e.detail["hp_lost"] for e in hits)}
    finally:
        c.sim._dispose_native_levels()

def main(path):
    data=load_all(path)
    registry=ItemRegistry({**data.items,**{i.id:i for i in POOL.values()}},data.config.max_items_per_unit)
    def legal(ids):
        try:
            registry.validate_loadout(tuple(POOL[i].id for i in ids))
        except ItemError:
            return False
        return True
    results=[]
    count=0
    for seconds in (10,30):
        s=historical(seconds)
        blocked=search(data,s,tuple(POOL),legal)
        assert blocked["status"]=="BLOCKED_TIMING" and blocked["evaluated"]==0
        assert blocked["candidates"]==84
        five=search(data,s,tuple(i for i in POOL if i!="red"),legal)
        assert five["status"]=="PASS" and five["candidates"]==56 and five["evaluated"]==156
        # Deliberately alternate recovery scenario, NOT an actual timing repair.
        alternate=search(data,replace(s,recovery=F(1,5)),tuple(POOL),legal)
        assert alternate["status"]=="PASS" and alternate["candidates"]==84 and alternate["evaluated"]==259
        count+=five["evaluated"]+alternate["evaluated"]
        results.append({"seconds":seconds,"historical_full_pool":blocked,
            "historical_five_pool":five,"alternate_recovery_six_pool":alternate})
    bounds=[boundary(data,ids) for ids in (("red",),("red","morello"),("morello","red"),("red","red"))]
    assert bounds[1]["ticks"]==20 and bounds[2]["ticks"]==10
    print(json.dumps({"cases":count+len(bounds)+2,"evaluated":count,"results":results,
        "boundaries":bounds,"global_search_blocked":True,"product_release_allowed":False,
        "scope":"historical_mixed_burn_and_explicit_alternate_recovery_only","status":"PASS"},sort_keys=True))

if __name__=="__main__":
    main(sys.argv[1])
