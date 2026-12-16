"""Audit28: finite native packet boundary and resistance admission proof.

No autonomous fight claim. Reuse actual damage, shields, healing, targeting
and projectile APIs. Controlled timestamped inputs, independent rational
expectations; stable packet identity is supplied by the test producer.
"""
from fractions import Fraction as F
from dataclasses import replace
from math import isclose
import json,sys
from engine.loader import load_all
from engine.combat import DamageType,EventKind
from proc_contract import Action,DamageIntent,DamageAdmission
from mechanism_slice import compile_item,DeclarativeClock
from event_packet_slice import PacketProbe
from probability_slice import S
from explicit_clock_adapter import build

SPECS=(((0,3),100.,100.),((0,2),100.,100.))
HP=(20000,20000)
SC=replace(S,duration=F(15),passive=F(0),mana_cost=10000)
def rule(kind,percent,duration):
    return {"kind":kind,"percent":percent,"duration":duration}
ROWS={"armor":[rule("armor_shred",30,3)],"mr":[rule("mr_shred",30,5)],
      "weak":[rule("armor_shred",10,6)],"dual":[rule("armor_shred",30,3),rule("mr_shred",30,5)]}
DEFS={k:compile_item({"id":"SYNTH_RESIST_"+k,"name":k,"stats":{},"rules":rs}) for k,rs in ROWS.items()}
def check(a,b):
    assert isclose(a,float(b),abs_tol=.003,rel_tol=0),(a,b)
def refuse(fn):
    try:fn()
    except ValueError:return
    raise AssertionError("invalid packet admitted")

def resistance(data,ids):
    c=PacketProbe(data,SC,ids,SPECS,HP,definitions=DEFS)
    a=DamageAdmission()
    timers={};loss=[F(0),F(0)];rows=[]
    # first hit unshredded; second type sees post-first-hit reduction;
    # suppressed packet does not refresh; expiry before equal-time hit.
    events=[(0,0,"physical",True),(1,0,"magic",True),(2,1,"magic",True),
            (4,0,"physical",False),(5,0,"magic",False),(6,0,"physical",False),
            (6,1,"physical",True),(7,0,"physical",False),(8,1,"magic",False),
            (11,1,"magic",False),(12,1,"physical",True)]
    try:
        for serial,(time,i,kind,eligible) in enumerate(events):
            t=F(time);target=c.targets[i]
            c.now=t;c.sim.t=float(t);c.sim.tick_index+=1;c.expire()
            timers={k:v for k,v in timers.items() if v[1]>t}
            key="armor_shred" if kind=="physical" else "mr_shred"
            pct=max((v[0] for k,v in timers.items() if k[0]==i and k[2]==key),default=0)
            raw=F(100);d=raw*100/(200-pct)
            intent=DamageIntent(Action(c.actor.uid,serial,"cast"),0,target.uid,t,"primary")
            a.reserve([intent])
            before=target.current_hp
            c.sim.deal_damage(c.actor,target,float(raw),DamageType.PHYSICAL if kind=="physical" else DamageType.MAGIC,
                source_label="probe_resistance",can_crit=False,trigger_effects=eligible)
            check(before-target.current_hp,d)
            loss[i]+=d
            if eligible:
                for j,k in enumerate(ids):
                    for r in ROWS[k]:
                        timers[i,j,r["kind"]]=(r["percent"],t+r["duration"])
            for j,u in enumerate(c.targets):
                for label,attr in (("armor_shred","armor"),("mr_shred","magic_resist")):
                    expected=100-max((v[0] for k,v in timers.items() if k[0]==j and k[2]==label),default=0)
                    check(getattr(u.derived_stats(),attr),expected)
                assert len(u.status_effects)==sum(k[0]==j for k in timers)
                check(HP[j]-u.current_hp,loss[j])
            # A replay with the same stable identity is blocked before any
            # native call. Different index for the same action is allowed.
            snapshot=(tuple(u.current_hp for u in c.targets),len(c.sim.log.events),len(a.received))
            refuse(lambda:a.reserve([DamageIntent(intent.action,1,target.uid,t,"primary"),intent]))
            assert snapshot==(tuple(u.current_hp for u in c.targets),len(c.sim.log.events),len(a.received))
            rows.append({"time":time,"target":i,"kind":kind,"loss":float(d),"armor":target.derived_stats().armor,"mr":target.derived_stats().magic_resist})
        return {"ids":ids,"events":rows,"total_damage":float(sum(loss))}
    finally:c.sim._dispose_native_levels()

def finite(data):
    b=build(data,SC,F(0),target_specs=SPECS,target_max_health=(150,300))
    sim,actor,first=b.sim,b.actor,b.target
    second=sim.teams[1][1]
    a=DamageAdmission()
    serial=0
    def packet(t,source,target,raw):
        nonlocal serial
        sim.t=float(t);sim.tick_index+=1
        intent=DamageIntent(Action(source.uid,serial,"cast"),0,target.uid,F(t),"primary");serial+=1
        a.reserve([intent])
        return sim.deal_damage(source,target,raw,DamageType.TRUE,source_label="probe_finite",can_crit=False)
    try:
        actor.target_uid=first.uid
        assert sim._select_target(actor) is first
        sim.apply_shield(actor,100,duration=2,source_label="probe_timed_shield")
        check(packet(F(1),first,actor,60),0);check(actor.current_hp,900);check(actor.shield_amount,40)
        # Native simple shield/status ticker, controlled elapsed time only.
        actor.tick_statuses(2);check(actor.shield_amount,0)
        check(packet(F(2),first,actor,150),150);check(actor.current_hp,750)
        check(sim.heal(actor,500,source_label="probe_heal"),150);check(actor.current_hp,900)
        sim.t=2.25;sim._auto_attack(actor,first)
        assert len(sim.projectiles)==1
        remaining=sim.projectiles[0].remaining
        mana=actor.current_mana
        check(packet(F(5,2),actor,first,1000),150)
        assert first.current_hp==0 and not first.alive
        assert sim._select_target(actor) is second
        # Explicit native ticker seam: committed projectile still owns old
        # target identity; it does not retarget or grant mana after fizzle.
        sim.t=3;sim._advance_projectiles(remaining+1e-6)
        assert not sim.projectiles and actor.current_mana==mana
        assert any(e.kind==EventKind.PROJECTILE_FIZZLE for e in sim.log.events)
        check(second.current_hp,300)
        check(packet(F(4),actor,second,100),100)
        check(sim.heal(first,1000,source_label="probe_dead_heal"),0)
        check(packet(F(5),actor,second,500),200)
        assert sim._select_target(actor) is None and not second.alive
        check(sim.damage_dealt[actor.uid],450)
        return {"primary_hp_loss":150,"secondary_hp_loss":300,"total_damage":450,"fixed_horizon_dps":90,
                "shield_absorbed":60,"shield_expired":40,"healed":150,"retarget":True,"fizzle":True,"all_dead":True}
    finally:sim._dispose_native_levels()

def admission_checks():
    a=DamageAdmission();act=Action(1,1,"cast")
    p=DamageIntent(act,0,2,F(1),"primary");q=DamageIntent(act,1,2,F(1),"primary")
    refuse(lambda:a.reserve([p,DamageIntent(act,0,3,F(1),"secondary")]))
    assert not a.received
    assert a.reserve([p,q])==(p,q)  # distinct packets to same target
    refuse(lambda:a.reserve([DamageIntent(act,2,2,F(2),"primary"),p]))
    assert len(a.received)==2
    refuse(lambda:a.reserve([DamageIntent(act,3,2,F(0),"primary")]))
    assert len(a.received)==2
    a.reserve([DamageIntent(Action(2,1,"cast"),0,2,F(1),"primary")])
    assert len(a.received)==3
    refuse(lambda:a.reserve([]))
    return 5

def main(path):
    data=load_all(path)
    rows=[resistance(data,ids) for ids in ((),("armor",),("mr",),("armor","mr"),
        ("armor","weak"),("weak","armor"),("dual",),("dual","dual"))]
    result=finite(data)
    guards=admission_checks()
    refuse(lambda:DeclarativeClock(data,SC,("armor",),SPECS,HP,definitions=DEFS))
    print(json.dumps({"cases":sum(len(r["events"]) for r in rows)+1+guards+1,
        "resistance_packet_checks":sum(len(r["events"]) for r in rows),"finite_scenario":result,"guards":guards+1,
        "rows":rows,"status":"PASS","global_search_blocked":True,"product_release_allowed":False,
        "scope":"controlled_resistance_packets_and_finite_native_boundary"},sort_keys=True))
if __name__=="__main__":main(sys.argv[1])
