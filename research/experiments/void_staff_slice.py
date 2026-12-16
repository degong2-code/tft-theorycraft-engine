"""Historical Void Staff slice; explicit post-hit shred hypothesis.

Reuse the actual upstream void_staff hook and strongest shred projection.
Only stationary high-HP targets, no crit, shields, heals or other debuffs.
The scope is one item type, 0-3 copies, not an all-item optimizer.
"""
from dataclasses import replace
from fractions import Fraction as F
from math import isclose
import json
import sys
from engine import effects
from engine.combat import DamageType,EventKind
from engine.loader import load_all
from engine.schema import ItemDef
from champion_timing_reference import historical
from historical_item_slice import oracle,catalog
from multi_target_slice import SplashClock

ID="research_s19_void_staff"
ITEM=ItemDef(id="DA_VoidStaff",display_name="Void Staff",is_component=False,
    category="advanced",stats={"ability_power":35,"attack_speed_pct":.15,"mana_regen":1},
    params={"MRShred":30,"MRShredDuration":5},effect_id=ID)

@effects.register(ID,effects.EffectTrigger.ON_HIT)
def shred(ctx):
    # Delegate actual status construction/refresh to pinned upstream.
    effects.void_staff(ctx)
    clock=ctx.sim.research_clock
    target=ctx.target
    if target is None:
        return
    for status in target.status_effects:
        if status.source=="mr_shred" and status.provider_uid==ctx.source.uid and status.item_index==ctx.item_index:
            clock.deadlines[(target.uid,status.item_index)]=(status,clock.now+5)
            clock.schedule(clock.now+5,"expire")

def expire_target_statuses(target,now,*stores):
    owned=[(store,key,status,end) for store in stores
        for key,(status,end) in store.items() if key[0]==target.uid]
    assert {id(status) for _,_,status,_ in owned}=={id(status) for status in target.status_effects}
    for _,_,status,end in owned:
        status.remaining=float(max(F(0),end-now))
    target.tick_statuses(0)
    for store,key,status,end in owned:
        if end<=now:
            del store[key]

class ShredClock(SplashClock):
    """Common four-item path; only Void Staff owns target statuses here."""
    def __init__(self,data,s,ids,specs,mode="adjacent",explicit=()):
        self.deadlines={}
        self.copies=ids.count("void")
        super().__init__(data,s,ids,specs,mode,explicit,definitions={**catalog(),"void":ITEM})
    def expire(self):
        super().expire()
        for target in self.targets:
            expire_target_statuses(target,self.now,self.deadlines)
    def spell_packet(self,target,raw,label):
        # Enable only actual registered Void Staff outgoing hook in this scope.
        self.sim.deal_damage(self.actor,target,raw,DamageType.MAGIC,source_label=label,
            can_crit=False,trigger_effects=bool(self.copies))

class VoidClock(ShredClock):
    def __init__(self,data,s,copies,specs):
        super().__init__(data,s,("void",)*copies,specs)

SPECS=(((0,3),100.,100.),((0,2),0.,100.),((0,4),0.,50.),((0,0),0.,100.))

def verify(data,seconds,copies):
    s=historical(seconds)
    c=VoidClock(data,s,copies,SPECS)
    try:
        c.run()
        speed=F(7,10)*(1+F(15*copies,100))
        period=1/speed
        model=replace(s,period=period,windup=s.windup*period/s.period)
        trace,_,mana=oracle(model,(),regen_rate=copies)
        # Independent interval model, no engine hooks/status API.
        deadlines={}
        rows=[]
        ap=1+F(35*copies,100)
        def hit(t,i,raw,kind):
            armor,mr=SPECS[i][1:]
            resist=F(armor if kind=="auto" else mr)
            if kind!="auto" and deadlines.get(i,F(-1))>t:
                resist*=F(7,10)
            rows.append((round(float(t),4),c.targets[i].uid,kind,float(raw*100/(100+resist))))
            if copies and kind!="research_passive":
                deadlines[i]=t+5
        for t,k,d,_ in sorted(trace,key=lambda e:e[0]):
            if k=="attack_hit":
                hit(t,0,d,"auto")
            elif k=="passive_hit":
                hit(t,0,d*ap,"research_passive")
            elif k=="cast_hit":
                hit(t,0,d*ap,"research_cast")
                for i in (1,2):
                    hit(t,i,105*ap,"research_splash")
        logs=[e for e in c.sim.log.events if e.actor==c.actor.uid]
        actual=[(e.t,e.target,e.detail["via"],e.detail["hp_lost"]) for e in logs if e.kind==EventKind.DAMAGE]
        assert len(actual)==len(rows)
        for a,b in zip(actual,rows):
            assert a[:3]==b[:3] and isclose(a[3],b[3],abs_tol=.001),(copies,a,b)
        totals=[1e6-t.current_hp for t in c.targets]
        for i,target in enumerate(c.targets):
            expected=sum(d for _,uid,_,d in rows if uid==target.uid)
            assert isclose(totals[i],expected,abs_tol=.005)
            active=deadlines.get(i,F(-1))>s.duration
            assert len(target.status_effects)==(copies if active else 0)
            assert isclose(target.derived_stats().magic_resist,SPECS[i][2]*(.7 if active else 1))
        assert isclose(sum(totals),c.sim.damage_dealt[c.actor.uid],abs_tol=.005)
        assert isclose(c.actor.current_mana,float(mana))
        assert [e.t for e in logs if e.kind==EventKind.CAST]==[round(float(t),4) for t,k,_,_ in trace if k=="cast_start"]
        assert totals[3]==0
        # Replaying a real committed spell must fail BEFORE changing HP or logs.
        before=(tuple(t.current_hp for t in c.targets),len(c.sim.log.events),len(c.damage_packets))
        if c.committed_impacts:
            action=next(iter(c.committed_impacts))
            try:
                c.cast_impact(235,action.serial)
            except ValueError:
                pass
            else:
                raise AssertionError("duplicate impact allowed")
            assert before==(tuple(t.current_hp for t in c.targets),len(c.sim.log.events),len(c.damage_packets))
        return {"copies":copies,"seconds":seconds,"primary_damage":totals[0],
            "splash_damage":sum(totals[1:]),"total_damage":sum(totals),
            "primary_dps":totals[0]/seconds,"total_dps":sum(totals)/seconds,
            "cast_hits":sum(k=="cast_hit" for _,k,_,_ in trace)}
    finally:
        c.sim._dispose_native_levels()

def boundary(data,copies):
    c=VoidClock(data,historical(20),copies,SPECS)
    try:
        primary,secondary=c.targets[:2]
        results=[]
        # Same target first hit, refresh just before original expiry, then
        # exactly at refreshed expiry. Other target remains independent.
        for t,target in [(F(0),primary),(F(4),primary),(F(5),secondary),(F(9),primary)]:
            c.now=t
            c.sim.t=float(t)
            c.expire()
            before=target.current_hp
            c.spell_packet(target,100,"research_cast")
            results.append(before-target.current_hp)
            assert isclose(target.derived_stats().magic_resist,70)
            assert len(target.status_effects)==copies
        assert all(isclose(a,b,abs_tol=1e-6) for a,b in zip(results,[50,100/1.7,50,50]))
        c.now=F(10)
        c.expire()
        assert isclose(primary.derived_stats().magic_resist,70)
        assert isclose(secondary.derived_stats().magic_resist,100)
        return {"copies":copies,"hit_damage":results,"independent_expiry":True}
    finally:
        c.sim._dispose_native_levels()

def main(path):
    data=load_all(path)
    rows=[verify(data,sec,n) for sec in (10,30) for n in range(4)]
    bounds=[boundary(data,n) for n in (1,2,3)]
    print(json.dumps({"cases":len(rows)+len(bounds),"rows":rows,"boundaries":bounds,
        "scope":"historical_void_staff_hypothesis_only","global_search_blocked":True,
        "product_release_allowed":False,"status":"PASS"},sort_keys=True))

if __name__=="__main__":
    main(sys.argv[1])
