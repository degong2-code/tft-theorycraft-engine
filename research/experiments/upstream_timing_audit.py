"""Historical-parameter timing audit against pinned MIT combat core.

No live game validation. No actual items, crit, traits, resists or moving targets.
Compare legacy immediate cast to a delayed callback plus temporary disarm.
Neither is presumed to reproduce the external published timing model.
"""
from dataclasses import replace
from fractions import Fraction as F
from math import isclose
import json
import sys
from engine import effects
from engine.combat import CombatSimulator, DamageType, EventKind, place_team
from engine.hexgrid import Board, distance
from engine.items import ItemRegistry
from engine.loader import load_all
from engine.schema import AbilityDef
from engine.unit import UnitInstance, StatusEffect
from champion_timing_reference import historical, summary

ID="research_historical_timing_audit"


@effects.register(ID,effects.EffectTrigger.ON_ATTACK)
def passive(ctx):
    ctx.sim.deal_damage(ctx.source,ctx.target,ctx.number("passive"),
        DamageType.MAGIC,source_label="research_passive",can_crit=False,trigger_effects=False)


@effects.register(ID)
def cast(ctx):
    def hit():
        assert ctx.source.alive and ctx.target.alive
        ctx.sim.deal_damage(ctx.source,ctx.target,235,DamageType.MAGIC,
            source_label="research_cast",can_crit=False,trigger_effects=False)
    if ctx.param("delayed"):
        ctx.source.add_status(StatusEffect("research_cast_action",remaining=.8,disarm=True))
        ctx.sim.schedule_effect(.8,hit)
    else:
        hit()


def main(path):
    data=load_all(path)
    registry=ItemRegistry(data.items,data.config.max_items_per_unit)
    base=data.champions["TFT17_Kindred"]
    dummy_base=data.champions["TFT17_Poppy"]
    dummy=replace(dummy_base,traits=(),ability=None,stats=replace(dummy_base.stats,
        health=(1e6,)*3,armor=0.,magic_resist=0.,attack_damage=(0.,)*3,attack_speed=.01,
        starting_mana=0.,max_mana=1e6,mana_per_attack=0.,crit_chance=0.))
    rows=[]
    for duration in (10,30):
        for dt in (.05,.01):
            for delayed in (False,True):
                champ=replace(base,traits=(),ability=AbilityDef("Research spell","mana",ID,
                    params={"delayed":delayed,"passive":56}),
                    stats=replace(base.stats,health=(900.,)*3,attack_damage=(15.,)*3,
                    attack_speed=.7,attack_range=4,crit_chance=0.,starting_mana=0.,
                    max_mana=50.,mana_per_attack=10.))
                actor=UnitInstance(champ,1,registry=registry)
                target=UnitInstance(dummy,1,registry=registry)
                board=Board()
                place_team([actor],[(0,3)],team=0,board=board)
                place_team([target],[(0,3)],team=1,board=board)
                dist=distance(actor.position,target.position)
                assert 0<dist<=4
                ticks=round(duration/dt)
                cfg=replace(data.config.combat,tick_seconds=dt,max_duration_seconds=(ticks-.5)*dt,
                    sudden_death_start_seconds=duration+100,mana_lock_seconds=.8,
                    role_mana_per_second={},damage_mana_roles=frozenset(),
                    projectile_hexes_per_second=dist/.17)
                sim=CombatSimulator([actor],[target],data,seed=11,board=board,config=cfg)
                result=sim.run()
                assert result.ticks==ticks and isclose(result.duration,duration)
                assert actor.alive and target.alive
                assert sim.damage_dealt.get(target.uid,0)==0
                logs=[e for e in result.log.events if e.actor==actor.uid]
                hits=[e for e in logs if e.kind==EventKind.DAMAGE and e.detail["via"]=="auto"]
                passives=[e for e in logs if e.kind==EventKind.DAMAGE and e.detail["via"]=="research_passive"]
                casts=[e for e in logs if e.kind==EventKind.CAST]
                impacts=[e for e in logs if e.kind==EventKind.DAMAGE and e.detail["via"]=="research_cast"]
                assert len(hits)==len(passives) and casts
                assert len(impacts)<=len(casts)
                assert all(e.t<=duration+1e-6 for e in hits+passives+impacts)
                for a,b in zip(casts,impacts):
                    delay=b.t-a.t
                    assert abs(delay-(.8 if delayed else 0))<=dt+.0001
                expected=71*len(hits)+235*len(impacts)
                assert isclose(sim.damage_dealt[actor.uid],expected,abs_tol=1e-6)
                assert isclose(1e6-target.current_hp,expected,abs_tol=1e-6)
                ref=summary(historical(duration))
                rows.append({"seconds":duration,"tick":dt,"delayed_cast":delayed,"distance_hexes":dist,
                    "hits":len(hits),"cast_starts":len(casts),"cast_hits":len(impacts),
                    "first_cast_seconds":casts[0].t,"dps":expected/duration,
                    "reference_first_cast_delta":round(casts[0].t-ref["first_cast_seconds"],6),
                    "reference_dps_delta":round(expected/duration-ref["dps"],6)})
    print(json.dumps({"scope":"historical_hypothesis_only","rows":rows,
                      "product_release_allowed":False,"status":"PASS"},sort_keys=True))


if __name__=="__main__":
    main(sys.argv[1])
