"""Audit27: controlled real native packets, not a complete combat timeline.
Attacks, received damage and pre-resolved crits use native dispatch, never
manual hook invocation. Independent rational ledger tests per-copy stack caps,
post-packet rewards, expiry and persistent threshold shields.
"""
from fractions import Fraction as F
from dataclasses import replace
from math import isclose
import json,sys
from engine.loader import load_all
from engine.combat import DamageType,EventKind
from mechanism_slice import compile_item,DeclarativeClock
from probability_slice import S,SPECS,HP

class PacketProbe(DeclarativeClock):
    event_probe_mode=True

def item(key,rules):
    return compile_item({"id":"SYNTH_EVENT_"+key,"name":key,"stats":{},"rules":rules})
STACK={"kind":"event_stat_stack","event":["attack_landed","damage_received"],
    "stats":{"ability_power":10,"attack_damage_pct":.1},"cap":2,"duration":None,
    "capstone":{"attack_speed_pct":.2}}
CRIT={"kind":"event_stat_stack","event":"critical_packet","stats":{"damage_amp":.05},"cap":2,"duration":2}
SHIELD={"kind":"threshold_shield","fraction":.5,"shield_fraction":.2}
DEFS={"stack":item("stack",[STACK]),"crit":item("crit",[CRIT]),"shield":item("shield",[SHIELD])}
SC=replace(S,duration=F(10),passive=F(0),mana_cost=10000)

def probe(data,ids,events):
    c=PacketProbe(data,SC,ids,SPECS,HP,definitions=DEFS)
    stacks=[[] for _ in ids]
    rewarded=set()
    shielded=set()
    hp=F(900);shield=F(0);out=F(0);results=[]
    try:
        for t,event,raw in events:
            c.now=F(t);c.sim.t=float(t);c.sim.tick_index+=1;c.expire()
            for held in stacks:held[:]=[end for end in held if end>t]
            amp=1+F(1,20)*sum(len(stacks[i]) for i,k in enumerate(ids) if k=="crit")
            if event=="attack":
                c.sim._land_attack(c.actor,c.target,float(raw),DamageType.TRUE,False)
                out+=raw*amp
            elif event in ("crit","ordinary"):
                # Raw is already resolved damage (no second crit roll).
                c.sim.deal_damage(c.actor,c.target,float(raw),DamageType.TRUE,is_crit=event=="crit",can_crit=False,source_label="probe_outgoing")
                out+=raw*amp
            elif event=="incoming":
                c.sim.deal_damage(c.target,c.actor,float(raw),DamageType.TRUE,can_crit=False,source_label="probe_incoming")
                absorbed=min(shield,raw);shield-=absorbed;hp-=raw-absorbed
                assert hp>0
            else:raise AssertionError(event)
            for i,k in enumerate(ids):
                if k=="stack" and event in ("attack","incoming") and len(stacks[i])<2:
                    stacks[i].append(F(11))
                    if len(stacks[i])==2:rewarded.add(i)
                if k=="crit" and event=="crit" and len(stacks[i])<2:
                    stacks[i].append(t+2)
                if k=="shield" and event=="incoming" and hp<=450 and i not in shielded:
                    shielded.add(i);shield+=180
            stat=c.actor.derived_stats()
            n=sum(len(stacks[i]) for i,k in enumerate(ids) if k=="stack")
            crit_n=sum(len(stacks[i]) for i,k in enumerate(ids) if k=="crit")
            assert isclose(stat.ability_power,100+10*n,abs_tol=.002)
            assert isclose(stat.attack_damage,100+10*n,abs_tol=.002)
            assert isclose(stat.attack_speed,1+.2*len(rewarded),abs_tol=.00001)
            assert isclose(stat.damage_amp,.05*crit_n,abs_tol=.00001)
            assert isclose(c.actor.current_hp,float(hp),abs_tol=.002)
            assert isclose(c.actor.shield_amount,float(shield),abs_tol=.002)
            assert isclose(HP[0]-c.target.current_hp,float(out),abs_tol=.005)
            for i,held in enumerate(stacks):
                assert sum(x.source=="research_event_stack_0" and x.item_index==i for x in c.actor.status_effects)==len(held)
                assert sum(x.source=="research_event_stack_0_capstone" and x.item_index==i for x in c.actor.status_effects)==int(i in rewarded)
            results.append({"time":float(t),"event":event,"stacks":[len(x) for x in stacks],"capstones":len(rewarded),"hp":float(hp),"shield":float(shield),"outgoing":float(out),"amp":stat.damage_amp,"as":stat.attack_speed})
        return {"ids":ids,"events":results}
    finally:c.sim._dispose_native_levels()

def main(path):
    data=load_all(path)
    events=[(F(1,2),"attack",100),(F(1),"incoming",100),(F(3,2),"crit",100),
            (F(2),"crit",100),(F(5,2),"crit",100),(F(3),"ordinary",100),
            (F(7,2),"crit",100),(F(4),"incoming",350),(F(9,2),"incoming",100),
            (F(5),"attack",100),(F(6),"incoming",50)]
    rows=[probe(data,ids,events) for ids in ((),("stack",),("stack","stack"),("crit",),("crit","crit"),
           ("shield",),("shield","shield"),("stack","crit","shield"),("shield","crit","stack"))]
    for bad in ({**STACK,"event":["attack_landed","attack_landed"]},{**STACK,"duration":2},
                {**CRIT,"event":"unknown"},{**SHIELD,"fraction":0}):
        try:item("bad",[bad])
        except ValueError:pass
        else:raise AssertionError("invalid rule admitted")
    try:DeclarativeClock(data,SC,("stack",),SPECS,HP,definitions=DEFS)
    except ValueError:pass
    else:raise AssertionError("advanced rule admitted into unsupported timeline")
    print(json.dumps({"cases":sum(len(r["events"]) for r in rows)+5,"packet_checks":sum(len(r["events"]) for r in rows),
         "rows":rows,"invalid_rejected":5,"status":"PASS","global_search_blocked":True,"product_release_allowed":False,
         "scope":"synthetic_controlled_native_packet_sequence_not_timeline"},sort_keys=True))
if __name__=="__main__":main(sys.argv[1])
