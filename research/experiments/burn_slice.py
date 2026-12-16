"""Audit 18: actual Morellonomicon hook, shared burn ticker, real finite HP.

Historical research only. No inflated evaluation dummy for burn. Fixed-horizon
combat requires every target to survive; lethal behavior tested separately.
No retargeting, shields, incoming damage or other burn sources in this slice.
"""
from fractions import Fraction as F
from math import isclose
import json
import sys
from engine.combat import CombatSimulator, DamageType, EventKind
from engine.loader import load_all
from engine.schema import ItemDef
from historical_item_slice import catalog,oracle
from multi_target_slice import SplashClock,independent_adjacent
from champion_timing_reference import historical

ID="DA_Morellonomicon"
ITEM=ItemDef(id=ID,display_name="Morellonomicon",is_component=False,category="advanced",
    stats={"health":150,"ability_power":20,"mana_regen":1},
    effect_id="item_TFT_Item_Morellonomicon",
    params={"BurnPercent":1,"BurnDuration":10,"TicksPerSecond":1,"GrievousWoundsPercent":33})
POOL={**catalog(),"morello":ITEM}
SPECS=(((0,3),100.,100.),((0,2),0.,100.),((0,4),0.,50.),((0,0),0.,100.))

class FiniteHealthBoundary(ValueError):
    pass

class BurnSimulator(CombatSimulator):
    def apply_burn(self,source,target,pct_max_hp_per_second,duration,**kwargs):
        # Explicit historical NeverReset hypothesis; do not inherit Set17 default.
        kwargs["reset_tick_on_refresh"]=False
        old=self.burns.get(target.uid)
        super().apply_burn(source,target,pct_max_hp_per_second,duration,**kwargs)
        new=self.burns.get(target.uid)
        if new is None or new is old:
            return
        clock=self.research_clock
        if old is None:
            clock.phase[target.uid]=clock.now
        phase=clock.phase[target.uid]
        end=clock.now+F(str(duration))
        next_tick=phase+(clock.now-phase)//1+1
        while next_tick<=end and next_tick<=clock.s.duration:
            clock.schedule(next_tick,"expire")
            next_tick+=1
        clock.schedule(end,"expire")

class BurnClock(SplashClock):
    def __init__(self,data,s,ids,specs,healths,*,allow_boundary_death=False):
        if healths is None or any(i not in POOL for i in ids):
            raise ValueError("real max HP and supported loadout required")
        self.phase={}
        self.last=F(0)
        self.allow_boundary_death=allow_boundary_death
        self.ids=ids
        super().__init__(data,s,ids,specs,"adjacent",definitions=POOL,
            target_max_health=healths,simulator_cls=BurnSimulator)
        assert all(isclose(t.derived_stats().max_health,h) and isclose(t.current_hp,h)
            for t,h in zip(self.targets,healths))
    def expire(self):
        super().expire()
        dt=self.now-self.last
        assert dt>=0
        for target in self.targets:
            target.tick_statuses(float(dt))
        # Every scheduled tick has its own exact event; no coarse catch-up timestamps.
        self.sim._advance_burns(float(dt))
        self.last=self.now
        if not self.allow_boundary_death and any(not t.alive for t in self.targets):
            raise FiniteHealthBoundary("target death outside fixed-survival scope")
    def spell_packet(self,target,raw,label):
        self.sim.deal_damage(self.actor,target,raw,DamageType.MAGIC,
            source_label=label,can_crit=False,trigger_effects="morello" in self.ids)
    def advance(self,t):
        # Boundary harness only. Split at scheduled burn ticks, not ordinary actions.
        assert self.allow_boundary_death and t>=self.now
        while self.queue and self.queue[0][0]<=t:
            from heapq import heappop
            time,_,_,kind,_=heappop(self.queue)
            if kind=="expire":
                self.now=time
                self.sim.t=float(time)
                self.expire()
        self.now=t
        self.sim.t=float(t)
        self.expire()

def reference(s,ids,specs,healths):
    n=ids.count("morello")
    trace,ap,mana=oracle(s,ids,regen_rate=ids.count("shojin")+ids.count("archangel")+n,flat_ap=20*n)
    direct=[]
    for t,k,d,_ in sorted(trace,key=lambda e:e[0]):
        if k not in ("attack_hit","passive_hit","cast_hit"):
            continue
        via={"attack_hit":"auto","passive_hit":"research_passive","cast_hit":"research_cast"}[k]
        direct.append((t,0,via,d*100/(100+F(str(specs[0][1 if k=="attack_hit" else 2])))))
        if k=="cast_hit":
            for i,(slot,_,mr) in enumerate(specs[1:],1):
                if independent_adjacent(slot,specs[0][0]):
                    direct.append((t,i,"research_splash",d*105/s.active*100/(100+F(str(mr)))))
    # Union of refresh intervals per target, tick grid anchored on first hit.
    # Exact-expiry tick is included, subsequent application at same time starts anew.
    ticks=[]
    wound_end={}
    if n:
        for i,h in enumerate(healths):
            windows=[]
            for t,j,via,_ in direct:
                if j!=i or via=="research_passive":
                    continue
                wound_end[i]=t+10
                if windows and t<windows[-1][1]:
                    windows[-1][1]=t+10
                else:
                    windows.append([t,t+10])
            for start,end in windows:
                t=start+1
                while t<=min(end,s.duration):
                    ticks.append((t,i,"morellonomicon",F(str(h))/100))
                    t+=1
    rows=sorted(direct+ticks,key=lambda e:(e[0],e[2]!="morellonomicon",e[1]))
    totals=[sum((d for _,j,_,d in rows if i==j),F(0)) for i in range(len(specs))]
    if any(d>=h for d,h in zip(totals,healths)):
        raise FiniteHealthBoundary("oracle predicts target death; no censored ranking")
    return rows,totals,ap,mana,wound_end

def verify(data,s,ids,specs,healths):
    want,expected,ap,mana,wound_end=reference(s,ids,specs,healths)
    c=BurnClock(data,s,ids,specs,healths)
    try:
        c.run()
        logs=[e for e in c.sim.log.events if e.kind==EventKind.DAMAGE and e.actor==c.actor.uid]
        actual=sorted((e.t,e.target,e.detail["via"],e.detail["hp_lost"]) for e in logs)
        ref=sorted((round(float(t),4),c.targets[i].uid,via,float(d)) for t,i,via,d in want)
        assert len(actual)==len(ref),(ids,actual,ref)
        for a,b in zip(actual,ref):
            assert a[:3]==b[:3] and isclose(a[3],b[3],abs_tol=.001),(ids,a,b)
        burn=[e for e in logs if e.detail["via"]=="morellonomicon"]
        assert all(e.detail["type"]=="true" and not e.detail["crit"] for e in burn)
        losses=[h-t.current_hp for h,t in zip(healths,c.targets)]
        assert all(isclose(a,float(b),abs_tol=.005) for a,b in zip(losses,expected))
        assert isclose(sum(losses),c.sim.damage_dealt.get(c.actor.uid,0),abs_tol=.005)
        assert isclose(c.actor.current_mana,float(mana),abs_tol=1e-6)
        assert isclose(c.actor.derived_stats().ability_power,float(ap),abs_tol=.0005)
        for i,target in enumerate(c.targets):
            active=wound_end.get(i,F(-1))>s.duration
            assert isclose(target.healing_reduction,.33 if active else 0)
            assert (target.uid in c.sim.burns)==active
        return {"ids":ids,"seconds":float(s.duration),"max_hp":healths,"target_damage":losses,
            "primary_dps":losses[0]/float(s.duration),"total_dps":sum(losses)/float(s.duration),
            "burn_ticks":len(burn),"burn_damage":sum(e.detail["hp_lost"] for e in burn)}
    finally:
        c.sim._dispose_native_levels()

def boundaries(data,n):
    c=BurnClock(data,historical(25),("morello",)*n,SPECS,(1000,2000,3000,1000),allow_boundary_death=True)
    try:
        a,b=c.targets[:2]
        c.spell_packet(a,100,"research_cast") # 50 direct vs MR100
        assert isclose(a.current_hp,950)
        assert isclose(a.healing_reduction,.33)
        c.advance(F(1,2))
        c.spell_packet(a,100,"research_cast")
        c.spell_packet(b,100,"research_splash")
        assert len(c.sim.burns)==2
        c.advance(F(1))
        assert isclose(a.current_hp,890) and isclose(b.current_hp,1950)
        c.advance(F(3,2))
        assert isclose(b.current_hp,1930)
        assert isclose(c.sim.heal(a,30),20.1)
        c.advance(F(21,2))
        assert not c.sim.burns and a.healing_reduction==b.healing_reduction==0
        # A tick exactly at expiry is counted: first phase 1..10, second 1.5..10.5.
        hits=[e for e in c.sim.log.events if e.kind==EventKind.DAMAGE and e.detail["via"]=="morellonomicon"]
        assert len(hits)==20
        assert sum(e.detail["hp_lost"] for e in hits)==300
        assert all(e.actor==c.actor.uid for e in hits)
        c.advance(F(20))
        assert len([e for e in c.sim.log.events if e.kind==EventKind.DAMAGE and e.detail["via"]=="morellonomicon"])==20
        # Reapplication after expiry, finite current HP and actual overkill clamp.
        c.spell_packet(a,100,"research_cast")
        a.current_hp=5
        before=c.sim.damage_dealt[c.actor.uid]
        c.advance(F(21))
        assert not a.alive and a.current_hp==0
        assert isclose(c.sim.damage_dealt[c.actor.uid]-before,5)
        c.advance(F(25))
        assert isclose(c.sim.damage_dealt[c.actor.uid]-before,5)
        return {"copies":n,"ticks_before_reapplication":len(hits),"burn_damage":300,
            "heal_received":20.1,"lethal_tick_actual_loss":5}
    finally:
        c.sim._dispose_native_levels()

def main(path):
    data=load_all(path)
    rows=[]
    for seconds in (10,30):
        for healths in ((20000,12000,16000,1000),(12000,20000,12000,1000)):
            for ids in ((),("morello",),("morello",)*2,("morello",)*3,
                        ("deathcap","morello","shojin"),("archangel","archangel","morello")):
                rows.append(verify(data,historical(seconds),ids,SPECS,healths))
    bounds=[boundaries(data,n) for n in (1,2,3)]
    try:
        verify(data,historical(30),("morello",),SPECS,(100,100,100,100))
    except FiniteHealthBoundary:
        pass
    else:
        raise AssertionError("lethal candidate silently ranked")
    # Actual runtime guard, independently of oracle admission.
    c=BurnClock(data,historical(30),("morello",),SPECS,(100,100,100,100))
    try:
        try:
            c.run()
        except (FiniteHealthBoundary,AssertionError):
            assert any(not t.alive for t in c.targets)
        else:
            raise AssertionError("runtime admitted death")
    finally:
        c.sim._dispose_native_levels()
    print(json.dumps({"cases":len(rows)+len(bounds)+2,"rows":rows,"boundaries":bounds,
        "finite_health_rejected":True,"global_search_blocked":True,
        "product_release_allowed":False,"scope":"historical_morello_fixed_survival_and_lethal_boundary",
        "status":"PASS"},sort_keys=True))

if __name__=="__main__":
    main(sys.argv[1])
