"""Audit26: common role conditions and bounded event stacks.

Native modifiers, status ownership, and item damage hooks are reused.
Synthetic fixed-cadence, noncritical, surviving target tests only.
Conditional amp applies to admitted auto and cast packets, not passive riders.
"""
from fractions import Fraction as F
from dataclasses import replace
from itertools import permutations
from math import isclose,prod
import json,sys
from engine.loader import load_all
from engine.combat import EventKind
from mechanism_slice import compile_item,DeclarativeClock
from probability_slice import S,SPECS,HP

ROWS={
 "role":{"kind":"role_stats","roles":["Tank","Fighter"],"matching":{"armor":30,"magic_resist":30},"otherwise":{"attack_damage_pct":.1,"ability_power":10}},
 "amp":{"kind":"target_role_amp","roles":["Tank"],"factor":1.2},
 "stack":{"kind":"event_stat_stack","event":"attack_landed","stats":{"attack_damage_pct":.1,"ability_power":10},"cap":2,"duration":None},
 "timed":{"kind":"event_stat_stack","event":"attack_landed","stats":{"attack_damage_pct":.2,"ability_power":20},"cap":2,"duration":2},
}
def item(k,r):
    return compile_item({"id":"SYNTH_COND_"+k,"name":k,"stats":{},"rules":[r]})
DEFS={k:item(k,r) for k,r in ROWS.items()}

def oracle(s,ids,actor_role,target_roles):
    # Independent discrete action recurrence. Per-copy lists of expiry times.
    stacks=[[] for _ in ids]
    mana=F(s.starting_mana);lock=F(0);now=F(0);events=[];casts=[];loss=[F(0),F(0)]
    backline=actor_role not in ("Tank","Fighter")
    base=F(1,10)*ids.count("role") if backline else F(0)
    def stat(t):
        bonus=base
        for k,held in zip(ids,stacks):
            if k in ("stack","timed"):
                held[:]=[end for end in held if end>t]
                bonus+=len(held)*(F(1,10) if k=="stack" else F(1,5))
        return 1+bonus
    def hit(t,i,label,raw):
        if t>s.duration or raw==0:return
        amp=F(6,5)**ids.count("amp") if target_roles[i]=="Tank" and label!="research_passive" else F(1)
        d=raw*amp
        loss[i]+=d
        events.append((round(float(t),4),i,label,float(d)))
    while now<=s.duration:
        if now>=lock and mana>=s.mana_cost:
            mana-=s.mana_cost;lock=now+s.mana_lock;casts.append(round(float(now),4))
            impact=now+s.cast_effect_delay
            if impact<=s.duration:
                factor=stat(impact)
                hit(impact,0,"research_cast",s.active*factor)
                hit(impact,1,"research_splash",100*factor)
            now+=s.cast_action
        else:
            launch=now+s.windup;impact=launch+s.flight
            if impact>s.duration:break
            hit(impact,0,"auto",s.ad*stat(launch))
            stat(impact)
            for k,held in zip(ids,stacks):
                if k in ("stack","timed") and len(held)<2:
                    held.append(s.duration+1 if k=="stack" else impact+2)
            hit(impact,0,"research_passive",s.passive*stat(impact))
            if impact>=lock:mana+=s.mana_per_hit
            now+=s.period
    factor=stat(s.duration)
    return events,casts,loss,factor,mana,[len(x) for x in stacks]

def verify(data,s,ids,role,targets):
    events,casts,loss,factor,mana,counts=oracle(s,ids,role,targets)
    c=DeclarativeClock(data,s,ids,SPECS,HP,definitions=DEFS,splash_at_100=F(100),actor_role=role,target_roles=targets)
    try:
        c.run()
        stat=c.actor.derived_stats()
        assert isclose(stat.attack_damage,float(s.ad*factor),abs_tol=.002)
        assert isclose(stat.ability_power,float(100*factor),abs_tol=.002)
        assert isclose(c.actor.current_mana,float(mana),abs_tol=.001)
        if role in ("Tank","Fighter"):
            # Explicit fixture base armor/MR 20, known from pinned data.
            assert isclose(stat.armor,20+30*ids.count("role"))
            assert isclose(stat.magic_resist,20+30*ids.count("role"))
        else:
            assert isclose(stat.armor,20) and isclose(stat.magic_resist,20)
        for i,n in enumerate(counts):
            assert sum(x.source.startswith("research_event_stack_") and x.item_index==i for x in c.actor.status_effects)==n
        got=[(e.t,next(i for i,t in enumerate(c.targets) if t.uid==e.target),e.detail["via"],e.detail["hp_lost"]) for e in c.sim.log.events if e.actor==c.actor.uid and e.kind==EventKind.DAMAGE]
        assert len(got)==len(events),(ids,got,events)
        for a,b in zip(got,events):
            assert a[:3]==b[:3] and isclose(a[3],b[3],abs_tol=.003),(ids,a,b)
        assert [e.t for e in c.sim.log.events if e.actor==c.actor.uid and e.kind==EventKind.CAST]==casts
        assert all(isclose(h-t.current_hp,float(d),abs_tol=.005) for h,t,d in zip(HP,c.targets,loss))
        return {"ids":ids,"role":role,"targets":targets,"seconds":float(s.duration),"ad":stat.attack_damage,
            "ap":stat.ability_power,"armor":stat.armor,"stacks":counts,"casts":len(casts),"primary_dps":float(loss[0]/s.duration),"total_dps":float(sum(loss)/s.duration)}
    finally:c.sim._dispose_native_levels()

def main(path):
    data=load_all(path)
    rows=[]
    for role in ("Tank","Marksman"):
        for targets in (("Tank","Marksman"),("Marksman","Tank")):
            for ids in ((),("role",),("amp",),("amp","amp"),("stack",),("timed",),("stack","stack"),("role","stack","amp")):
                rows.append(verify(data,S,ids,role,targets))
    # Exact expiry and reapplication at the same timestamp (attacks at .5/1.5/2.5).
    s=replace(S,duration=F(5,2),mana_cost=10000)
    rows.append(verify(data,s,("timed",),"Marksman",("Tank","Marksman")))
    assert rows[-1]["stacks"]==[2] and isclose(rows[-1]["ap"],140,abs_tol=.002)
    for ids in permutations(("role","timed","amp")):
        rows.append(verify(data,S,ids,"Marksman",("Tank","Marksman")))
    bad=[{**ROWS["role"],"roles":["unknown"]},{**ROWS["amp"],"factor":.5},
        {**ROWS["stack"],"cap":0},{**ROWS["timed"],"duration":0},
        {**ROWS["stack"],"event":"damage_taken"},{**ROWS["stack"],"stats":{"unknown":1}}]
    for r in bad:
        try:item("bad",r)
        except ValueError:pass
        else:raise AssertionError("unknown condition accepted")
    print(json.dumps({"cases":len(rows)+len(bad),"engine_oracle_cases":len(rows),"invalid_rejected":len(bad),
        "results":rows,"status":"PASS","global_search_blocked":True,"product_release_allowed":False,
        "scope":"synthetic_role_conditions_and_attack_stack_expiry"},sort_keys=True))
if __name__=="__main__":main(sys.argv[1])
