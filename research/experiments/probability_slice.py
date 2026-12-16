"""Audit24: exact short-horizon probability via native core replay.

Only independent Bernoulli outcomes, constant crit chance <=1, fixed attack
cadence, fixed living targets, no dynamic effects except mana and Precision.
No live-game probability claim. A bounded exhaustive replay is not a scalable
optimizer; exceeding the budget raises rather than truncating probability.
"""
from collections import defaultdict
from fractions import Fraction as F
from dataclasses import replace
from math import isclose
import json
import sys
from engine.combat import EventKind
from engine.loader import load_all
from champion_timing_reference import Scenario
from mechanism_slice import DeclarativeClock,compile_item
from multi_target_slice import independent_adjacent

class NeedBranch(Exception):
    pass

class BudgetExceeded(ValueError):
    pass

class BranchDraw:
    """A prescribed Bernoulli trace; fail on an unknown extra RNG consumer."""
    def __init__(self,bits,p):
        self.bits=bits
        self.p=p
        self.used=0
    def random(self):
        if self.p in (0,1):
            return 0.0 if self.p==1 else .999999999
        if self.used==len(self.bits):
            raise NeedBranch()
        bit=self.bits[self.used]
        self.used+=1
        # Interior points of the two probability intervals, not a new crit rule.
        return float(self.p/2 if bit else (1+self.p)/2)

def enumerate_paths(run,p,limit=4096):
    if not 0<=p<=1:
        raise ValueError("invalid probability")
    pending=[((),F(1))]
    rows={}
    attempts=0
    while pending:
        bits,mass=pending.pop()
        attempts+=1
        if attempts>limit:
            raise BudgetExceeded("exact branch budget exceeded")
        try:
            outcome=run(bits)
        except NeedBranch:
            if p in (0,1):
                raise AssertionError("unexpected deterministic branch")
            pending.extend(((bits+(False,),mass*(1-p)),(bits+(True,),mass*p)))
        else:
            rows[bits]=(mass,outcome)
    assert sum(mass for mass,_ in rows.values())==1
    return rows,attempts

SPECS=(((0,3),0.,0.),((0,2),0.,0.))
HP=(20000,20000)
S=Scenario(F(18,5),F(1),F(1,4),F(1,4),F(1,2),F(1),F(1,2),F(1),0,13,10,F(100),F(40),F(200))

class ProbabilityClock(DeclarativeClock):
    stochastic_mode=True

def item(name,stats,rules):
    return compile_item({"id":name,"name":name,"stats":stats,"rules":rules})

def definitions(p,precision_copies,normal,critical):
    defs={"mana":item("SYNTH_MANA",{"crit_chance":float(p)},[{"kind":"attack_mana","normal":normal,"critical":critical}]),
          "precision":item("SYNTH_PRECISION",{},[{"kind":"precision","extra_crit_damage":.1}])}
    return defs,("mana",)+("precision",)*precision_copies

def native(data,s,p,precision_copies,normal,critical,bits,splash,*,equipped=None):
    defs,ids=definitions(p,precision_copies,normal,critical) if equipped is None else equipped
    c=ProbabilityClock(data,s,ids,SPECS,HP,definitions=defs,splash_at_100=splash)
    draw=BranchDraw(bits,p)
    try:
        stat=c.actor.derived_stats()
        assert isclose(stat.crit_chance,float(p),abs_tol=1e-7)
        assert isclose(stat.crit_damage,1.4+.1*max(0,precision_copies-1),abs_tol=1e-7)
        assert c.actor.has_precision==bool(precision_copies)
        c.sim.rng=draw
        c.run()
        assert draw.used==len(bits)
        events=[]
        for e in c.sim.log.events:
            if e.actor!=c.actor.uid:
                continue
            if e.kind==EventKind.DAMAGE:
                idx=next(i for i,t in enumerate(c.targets) if t.uid==e.target)
                events.append((e.t,idx,e.detail["via"],round(e.detail["hp_lost"],3)))
        casts=tuple(e.t for e in c.sim.log.events if e.actor==c.actor.uid and e.kind==EventKind.CAST)
        # Actual unrounded loss also checked; fixture has no mitigation/overkill.
        loss=tuple(round(h-t.current_hp,6) for h,t in zip(HP,c.targets))
        assert isclose(sum(loss),c.sim.damage_dealt.get(c.actor.uid,0),abs_tol=1e-5)
        return tuple(events),casts,F(str(round(c.actor.current_mana,6))),loss
    finally:
        c.sim._dispose_native_levels()

def oracle(s,p,precision_copies,normal,critical,bits,splash,*,ad_factor=F(1),ap_factor=F(1),as_factor=F(1)):
    # Independent action recurrence, no core or engine scheduler calls.
    draw=BranchDraw(bits,p)
    multiplier=F(14+max(0,precision_copies-1),10)
    mana=F(s.starting_mana)
    lock=F(0)
    now=F(0)
    events=[]
    casts=[]
    loss=[F(0),F(0)]
    def damage(t,i,via,raw,crit=False):
        d=raw*(multiplier if crit else 1)
        if d>0:
            events.append((round(float(t),4),i,via,round(float(d),3)))
            loss[i]+=d
    def crit():
        return draw.random()<float(p)
    # Fixed synthetic action/flight boundaries: all hits precede next decision.
    assert s.windup+s.flight+s.recovery==s.period and s.cast_effect_delay<s.cast_action
    period=s.period/as_factor
    windup=s.windup/as_factor
    assert windup+s.flight<=period, "overlapping impacts outside oracle scope"
    while now<=s.duration:
        if mana>=s.mana_cost and now>=lock:
            mana-=s.mana_cost
            casts.append(round(float(now),4))
            lock=now+s.mana_lock
            impact=now+s.cast_effect_delay
            if impact<=s.duration:
                damage(impact,0,"research_cast",s.active*ap_factor,bool(precision_copies) and crit())
                if splash:
                    damage(impact,1,"research_splash",splash*ap_factor,bool(precision_copies) and crit())
            now+=s.cast_action
        else:
            launch=now+windup
            hit=launch+s.flight
            if launch>s.duration:
                break
            critical_hit=crit()
            if hit<=s.duration:
                damage(hit,0,"auto",s.ad*ad_factor,critical_hit)
                damage(hit,0,"research_passive",s.passive*ap_factor)
                if hit>=lock:
                    mana+=s.mana_per_hit+(critical if critical_hit else normal)
            now+=period
    assert draw.used==len(bits)
    return tuple(events),tuple(casts),mana,tuple(float(d) for d in loss)

def aggregates(rows,s):
    mean=[F(0),F(0)]
    cast_dist=defaultdict(F)
    for mass,(_,casts,_,loss) in rows.values():
        for i,d in enumerate(loss):
            mean[i]+=mass*F(str(d))
        cast_dist[len(casts)]+=mass
    return {"expected_primary_dps":float(mean[0]/s.duration),
            "expected_total_dps":float(sum(mean)/s.duration),
            "expected_cast_starts":float(sum(n*p for n,p in cast_dist.items())),
            "cast_start_distribution":{str(k):str(v) for k,v in sorted(cast_dist.items())},
            "probability_mass":"1","terminal_paths":len(rows)}

def run_case(data,name,s,p,copies,normal,critical,splash=F(100)):
    a,n=enumerate_paths(lambda bits:native(data,s,p,copies,normal,critical,bits,splash),p)
    b,o=enumerate_paths(lambda bits:oracle(s,p,copies,normal,critical,bits,splash),p)
    assert a==b,(name,a,b)
    return {"name":name,"p":str(p),"precision_copies":copies,
            "native_attempts":n,"oracle_attempts":o,**aggregates(a,s)}

def main(path):
    data=load_all(path)
    rows=[]
    for name,p,copies in (("no_crit",F(0),0),("guaranteed_crit",F(1),0),
        ("conditional_mana",F(1,2),0),("precision_one",F(1,2),1),
        ("precision_two",F(1,2),2),("quarter_chance",F(1,4),1)):
        rows.append(run_case(data,name,S,p,copies,2,4))
    # At t=1 only the critical first auto reaches the threshold. At t=1.5
    # the cast hits iff first attack crit; mean-mana substitution casts always.
    short=replace(S,duration=F(8,5))
    exact=run_case(data,"threshold_counterexample",short,F(1,2),0,2,4)
    mean=run_case(data,"mean_mana_counterexample",short,F(1,2),0,3,3)
    assert exact["expected_cast_starts"]==.5 and mean["expected_cast_starts"]==1
    assert exact["expected_total_dps"]!=mean["expected_total_dps"]
    rows.extend((exact,mean))
    try:
        enumerate_paths(lambda bits:oracle(S,F(1,2),1,2,4,bits,F(100)),F(1,2),limit=1)
    except BudgetExceeded:
        pass
    else:
        raise AssertionError("branch budget not enforced")
    # Scope guard: do not silently admit stochastic data into old deterministic clock.
    defs,ids=definitions(F(1,2),1,2,4)
    try:
        DeclarativeClock(data,S,ids,SPECS,HP,definitions=defs)
    except ValueError:
        pass
    else:
        raise AssertionError("stochastic effect admitted by deterministic clock")
    print(json.dumps({"cases":sum(r["native_attempts"]+r["oracle_attempts"] for r in rows)+2,
        "terminal_paths":sum(r["terminal_paths"] for r in rows),"results":rows,
        "global_search_blocked":True,"product_release_allowed":False,"status":"PASS",
        "scope":"synthetic_exact_short_horizon_independent_bernoulli_only"},sort_keys=True))

if __name__=="__main__":
    main(sys.argv[1])
