"""Actual MIT resource grants driven by the scoped spell packet contract.

The effects are synthetic: +2 mana per admitted proc, at impact. No claim
that a particular TFT item/trait uses this rule. Reuse the actual splash clock.
"""
from dataclasses import replace
from fractions import Fraction as F
from math import isclose
import json
import sys
from engine.loader import load_all
from engine.combat import EventKind
from champion_timing_reference import historical
from multi_target_slice import SplashClock,DEFAULT
from proc_contract import Rule

class Probe(SplashClock):
    def __init__(self,data,s,specs,rules):
        super().__init__(data,s,(),specs,"adjacent")
        self.proc_rules=tuple(replace(r,owner=self.actor.uid) for r in rules)
        self.grants=[]
    def on_scoped_procs(self,grants):
        for grant in grants:
            actual=self.sim.grant_mana(self.actor,2,reason="research_scoped_proc")
            self.grants.append((grant,actual))

def run(data,s,specs,rules,expected_grants,locked=False):
    c=Probe(data,s,specs,rules)
    try:
        c.run()
        assert len(c.grants)==expected_grants
        assert all(isclose(gain,0 if locked else 2) for _,gain in c.grants)
        actual_mana=sum(gain for _,gain in c.grants)
        assert isclose(c.actor.current_mana,actual_mana,abs_tol=1e-6)
        logs=[e for e in c.sim.log.events if e.actor==c.actor.uid]
        assert sum(e.kind==EventKind.CAST for e in logs)==1
        assert sum(e.kind==EventKind.MANA and e.detail["reason"]=="research_scoped_proc" for e in logs)==(0 if locked else expected_grants)
        # 5 autos, 5 passive hits, 1 cast plus splash; no proc damage.
        expected_damage=590+105*len(c.secondaries)
        assert isclose(c.sim.damage_dealt[c.actor.uid],expected_damage,abs_tol=1e-6)
        assert isclose(sum(1e6-t.current_hp for t in c.targets),expected_damage,abs_tol=1e-6)
        return {"targets":1+len(c.secondaries),"rules":[r.scope for r in rules],
            "grants":expected_grants,"mana":actual_mana,"damage":expected_damage,"locked":locked}
    finally:
        c.sim._dispose_native_levels()

def main(path):
    data=load_all(path)
    base=historical()
    # Stop exactly on first cast impact; no following attack can affect mana.
    s=replace(base,duration=F(47,7)+base.cast_effect_delay)
    board=DEFAULT+(((0,2),0.,0.),((0,4),0.,0.),((0,0),0.,0.))
    rows=[]
    for specs in (DEFAULT,board):
        n=1 if specs==DEFAULT else 3
        for scope in ("action","target","packet"):
            rows.append(run(data,s,specs,(Rule("slot1",scope,0),),1 if scope=="action" else n))
    rows.append(run(data,s,board,(Rule("slot1","action",0),Rule("slot2","action",0)),2))
    rows.append(run(data,s,board,(Rule("slot1","target",0,roles=("primary",)),),1))
    rows.append(run(data,replace(s,mana_lock=F(1)),board,(Rule("slot1","target",0),),3,True))
    print(json.dumps({"cases":len(rows),"rows":rows,"scope":"synthetic_proc_contract_only",
        "global_search_blocked":True,"product_release_allowed":False,"status":"PASS"},sort_keys=True))

if __name__=="__main__":
    main(sys.argv[1])
