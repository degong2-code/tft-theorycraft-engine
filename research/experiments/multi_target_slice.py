"""Restricted multi-target damage slice using the same historical clock.

Fixed living targets, no shield/heal/overkill, no retargeting or incoming damage.
Adjacent hex splash is a historical hypothesis, explicit hits are a scenario.
DPS is HP loss / fixed duration. No live-game recommendation.
"""
from dataclasses import replace
from fractions import Fraction as F
from math import isclose,isfinite
import json
import sys
from engine.combat import DamageType,EventKind
from engine.hexgrid import distance
from engine.loader import load_all
from engine.items import ItemRegistry,ItemError
from historical_item_slice import HistoricalClock,catalog,oracle
from champion_timing_reference import historical
from loadout_search import loadouts,compare
from coverage_guard import Assessment
from research_optimizer import research_search
from proc_contract import Action, Packet, ProcLedger, DamageIntent, DamageAdmission

# Historical 2-star coefficient: 105 magic damage at 100 AP.
SPLASH_AT_100_AP=F(105)
DEFAULT=(((0,3),0.,0.),)

def target_selection(specs,mode,explicit=()):
    slots=tuple(slot for slot,_,_ in specs)
    if not slots or len(set(slots))!=len(slots):
        raise ValueError("nonempty unique target slots required")
    for slot,armor,mr in specs:
        if len(slot)!=2 or not all(type(v) is int for v in slot) or not (0<=slot[0]<4 and 0<=slot[1]<7):
            raise ValueError("invalid slot")
        if any(type(v) not in (float,int) or not isfinite(v) or v<0 for v in (armor,mr)):
            raise ValueError("invalid resistance")
    if mode=="adjacent":
        if explicit:
            raise ValueError("geometry and explicit hits cannot be mixed")
        return None
    if mode!="explicit" or len(set(explicit))!=len(explicit) or any(x not in slots[1:] for x in explicit):
        raise ValueError("invalid explicit secondary hit list")
    return set(explicit)


class SplashClock(HistoricalClock):
    splash_at_100=SPLASH_AT_100_AP
    def __init__(self,data,s,ids,specs,mode,explicit=(),*,definitions=None,**build_options):
        selected=target_selection(specs,mode,explicit)
        super().__init__(data,s,ids,target_specs=specs,definitions=definitions,**build_options)
        self.targets=tuple(self.sim.teams[1])
        assert self.targets[0] is self.target
        self.secondaries=tuple(u for u,(slot,_,_) in zip(self.targets[1:],specs[1:])
            if (distance(u.position,self.target.position)==1 if selected is None else slot in selected))
        self.splash_events=[]
        self.proc_ledger=ProcLedger()
        self.damage_admission=DamageAdmission()
        self.proc_rules=()
        self.damage_packets=[]
        self.committed_impacts=set()
    def cast_impact(self,damage,cast_id):
        action=Action(self.actor.uid,cast_id,'cast')
        if action in self.committed_impacts:
            raise ValueError('duplicate cast impact before damage')
        assert all(t.alive for t in (self.target,*self.secondaries))
        # All intended target packets are admitted before the first HP change.
        # The resolved ProcLedger still independently checks actual HP-loss scope.
        self.damage_admission.reserve(DamageIntent(action,i,t.uid,self.now,
            "primary" if i==0 else "secondary") for i,t in enumerate((self.target,*self.secondaries)))
        self.committed_impacts.add(action)
        before=self.target.current_hp
        self.spell_packet(self.target,damage,'research_cast')
        packets=[Packet(action,0,self.target.uid,self.now,'primary',before-self.target.current_hp)]
        # One spell cast, distinct damage packets; no repeated mana or attack hooks.
        ap=self.actor.derived_stats().ability_power
        raw=float(self.splash_at_100)*ap/100
        for target in self.secondaries:
            assert target.alive
            before=target.current_hp
            self.spell_packet(target,raw,"research_splash")
            loss=before-target.current_hp
            self.splash_events.append((self.now,target.uid,raw,loss))
            packets.append(Packet(action,len(packets),target.uid,self.now,'secondary',loss))
        # One resolved batch, explicit scope of outgoing research procs.
        # Existing core's victim-side hooks remain governed by the core.
        grants=self.proc_ledger.route(packets,self.proc_rules)
        self.damage_packets.extend(packets)
        self.on_scoped_procs(grants)

    def spell_packet(self,target,raw,label):
        self.sim.deal_damage(self.actor,target,raw,DamageType.MAGIC,
            source_label=label,can_crit=False,trigger_effects=False)

    def on_scoped_procs(self,grants):
        if grants:
            raise NotImplementedError('proc execution requires explicit handler')


def independent_adjacent(slot,primary):
    # Independent odd-r conversion, not engine distance().
    def cube(s):
        row,col=3-s[0],6-s[1]
        q=col-(row-(row&1))//2
        return q,row,-q-row
    return max(abs(a-b) for a,b in zip(cube(slot),cube(primary)))==1


def verify(data,s,ids,specs=DEFAULT,mode="adjacent",explicit=()):
    c=SplashClock(data,s,ids,specs,mode,explicit)
    try:
        c.run()
        expected,_,end_mana=oracle(s,ids)
        targets=c.targets
        primary=targets[0]
        sim=c.sim
        assert isclose(sim.config.armor_mitigation_constant,100)
        assert all(t.alive for t in targets)
        select=[i for i,(slot,_,_) in enumerate(specs) if i and
            (independent_adjacent(slot,specs[0][0]) if mode=="adjacent" else slot in explicit)]
        assert [targets.index(t) for t in c.secondaries]==select
        want=[]
        r,j,a=(ids.count(i) for i in ("deathcap","shojin","archangel"))
        for t,k,d,_ in expected:
            if k not in ("attack_hit","passive_hit","cast_hit"):
                continue
            via={"attack_hit":"auto","passive_hit":"research_passive","cast_hit":"research_cast"}[k]
            resist=specs[0][1 if k=="attack_hit" else 2]
            want.append((round(float(t),4),primary.uid,via,float(d)*100/(100+resist)))
            if k=="cast_hit":
                ap=(100+60*r+18*j+30*a+20*a*(t//5))*(1+F(15*r,100))
                for i in select:
                    want.append((round(float(t),4),targets[i].uid,"research_splash",
                        float(SPLASH_AT_100_AP*ap/100)*100/(100+specs[i][2])))
        logs=[e for e in sim.log.events if e.actor==c.actor.uid]
        actual=[(e.t,e.target,e.detail["via"],e.detail["hp_lost"]) for e in logs if e.kind==EventKind.DAMAGE]
        assert len(actual)==len(want),(ids,actual,want)
        for got,ref in zip(sorted(actual),sorted(want)):
            assert got[:3]==ref[:3] and isclose(got[3],ref[3],abs_tol=.001),(ids,got,ref)
        # Actual HP loss is unrounded; log attribution is rounded to 0.001.
        amounts=[1e6-t.current_hp for t in targets]
        for target,amount in zip(targets,amounts):
            assert isclose(amount,sum(d for _,uid,_,d in want if uid==target.uid),abs_tol=.005)
        assert isclose(sum(amounts),sim.damage_dealt.get(c.actor.uid,0),abs_tol=.005)
        assert all(sim.damage_dealt.get(t.uid,0)==0 for t in targets)
        assert isclose(c.actor.current_mana,float(end_mana),abs_tol=1e-6)
        assert [e.t for e in logs if e.kind==EventKind.CAST]==[round(float(t),4) for t,k,_,_ in expected if k=="cast_start"]
        assert len(c.splash_events)==len(select)*sum(k=="cast_hit" for _,k,_,_ in expected)
        assert len(c.damage_packets)==(1+len(select))*sum(k=="cast_hit" for _,k,_,_ in expected)
        assert len({(p.action,p.index) for p in c.damage_packets})==len(c.damage_packets)
        assert len({p.action for p in c.damage_packets})==sum(k=="cast_hit" for _,k,_,_ in expected)
        assert all(p.action.source==c.actor.uid for p in c.damage_packets)
        duration=float(s.duration)
        total=sum(amounts)
        result={"ids":ids,"seconds":duration,"mode":mode,"target_count":len(targets),
            "splash_targets":len(select),"cast_starts":sum(k=="cast_start" for _,k,_,_ in expected),
            "cast_hits":sum(k=="cast_hit" for _,k,_,_ in expected),
            "primary_damage":amounts[0],"splash_damage":sum(amounts[1:]),
            "total_damage":total,"primary_dps":amounts[0]/duration,
            "splash_dps":sum(amounts[1:])/duration,"total_dps":total/duration,
            "targets":[{"slot":slot,"armor":armor,"mr":mr,"damage":d,"dps":d/duration}
                for (slot,armor,mr),d in zip(specs,amounts)]}
        assert isclose(result["primary_damage"]+result["splash_damage"],result["total_damage"],abs_tol=.000002)
        return result
    finally:
        c.sim._dispose_native_levels()


def main(path):
    data=load_all(path)
    s=historical()
    # Two adjacent enemies, one deliberately outside the radius.
    board=DEFAULT+(((0,2),0.,0.),((0,4),0.,0.),((0,0),0.,0.))
    heterogeneous=(((0,3),100.,100.),((0,2),0.,100.),((0,4),0.,50.),((0,0),0.,0.))
    cases=[]
    for name,sc,specs,mode,explicit in [
        ("single",s,DEFAULT,"adjacent",()),
        ("two_adjacent",s,board,"adjacent",()),
        ("explicit_one",s,board,"explicit",((0,0),)),
        ("explicit_zero",s,board,"explicit",()),
        ("heterogeneous",s,heterogeneous,"adjacent",()),
        ("before_impact",replace(s,duration=F(47,7)+s.cast_effect_delay-F(1,10000)),board,"adjacent",()),
        ("at_impact",replace(s,duration=F(47,7)+s.cast_effect_delay),board,"adjacent",()),
    ]:
        cases.append({"name":name,**verify(data,sc,(),specs,mode,explicit)})
    assert all(isclose(r["total_damage"],d,abs_tol=1e-6) for r,d in zip(cases,[732.,942.,837.,732.,488.5,355.,800.]))
    assert cases[1]["targets"][-1]["damage"]==0
    assert cases[1]["primary_damage"]==cases[0]["primary_damage"]
    rejected=0
    for specs,mode,explicit in [(board,"explicit",((0,3),)),(board,"explicit",((0,2),(0,2))),
        (board,"adjacent",((0,2),)),(DEFAULT+DEFAULT,"adjacent",()),(DEFAULT,"unknown",())]:
        try:
            target_selection(specs,mode,explicit)
        except ValueError:
            rejected+=1
    assert rejected==5
    defs=catalog()
    registry=ItemRegistry({**data.items,**{i.id:i for i in defs.values()}},data.config.max_items_per_unit)
    def legal(ids):
        try:
            registry.validate_loadout(tuple(defs[i].id for i in ids))
        except ItemError:
            return False
        return True
    rankings=[]
    for sec in (10,30):
        rows=[verify(data,historical(sec),ids,board) for ids in loadouts(tuple(defs),3,(),legal)]
        assert len(rows)==10
        # Rank independently on the two objectives, same candidate universe.
        primary=max(rows,key=lambda r:r["primary_dps"])
        total=max(rows,key=lambda r:r["total_dps"])
        selected=verify(data,historical(sec),("shojin",),board)
        rankings.append({"seconds":sec,"candidates":len(rows),"primary_best":primary,
            "total_best":total,"selected":selected,
            "primary_comparison":compare(primary["primary_dps"],selected["primary_dps"]),
            "total_comparison":compare(total["total_dps"],selected["total_dps"])})
    calls=[]
    for objective in ("primary_dps","total_dps"):
        blocked=research_search(tuple(defs),3,(),legal,
            {i:Assessment("HANDLER_PRESENT","historical hypothesis") for i in defs},
            Assessment("UNVERIFIED","historical multi-target model"),(11,),
            lambda *a:calls.append(a),("shojin",),verified_build=False,complete_catalog=False)
        assert blocked["status"]=="BLOCKED_EVIDENCE" and not calls
    print(json.dumps({"cases":len(cases)+22,"boundary_cases":cases,"rankings":rankings,
        "invalid_scenarios_rejected":rejected,"scope":"historical_hypothesis_multi_target_only",
        "global_search_blocked":True,"product_release_allowed":False,"status":"PASS"},sort_keys=True))


if __name__=="__main__":
    main(sys.argv[1])
