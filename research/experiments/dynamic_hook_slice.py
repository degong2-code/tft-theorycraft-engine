"""Synthetic dynamic-hook integration against pinned MIT upstream, not a live model."""
from dataclasses import replace
from math import isclose
import json
import sys
from engine import effects
from engine.combat import CombatSimulator, DamageType, EventKind, place_team
from engine.hexgrid import Board
from engine.items import ItemRegistry
from engine.loader import load_all
from engine.native_stats import NativeStatModifier
from engine.schema import AbilityDef, ItemDef
from engine.unit import UnitInstance, StatusEffect

ABILITY = "research_dynamic_passive_active"
ITEM = "research_dynamic_item"


@effects.register(ITEM, effects.EffectTrigger.ON_ATTACK)
def item_attack(ctx):
    # One independent contribution per landed attack; no actual TFT item.
    ctx.source.add_status(StatusEffect("research_stack", native_modifiers=(
        NativeStatModifier("AttackDamage","AddBase",1,.2,attribute_owner="TFTDamageAttributes"),
        NativeStatModifier("AbilityPower","AddBase",1,.1,attribute_owner="TFTDamageAttributes"),
    )))
    ctx.sim.grant_mana(ctx.source,5,reason="research_item")


@effects.register(ABILITY, effects.EffectTrigger.ON_ATTACK)
def passive(ctx):
    ctx.sim.deal_damage(ctx.source,ctx.target,.4*ctx.source.derived_stats().ability_power,
                        DamageType.MAGIC,source_label="research_passive",
                        trigger_effects=False,can_crit=False)


@effects.register(ABILITY)
def active(ctx):
    # The legacy upstream mana lock must reject this attempted gain.
    assert ctx.sim.grant_mana(ctx.source,7,reason="research_locked_attempt")==0
    ctx.sim.deal_damage(ctx.source,ctx.target,.8*ctx.source.derived_stats().ability_power,
                        DamageType.MAGIC,source_label="research_cast",
                        trigger_effects=False,can_crit=False)


def main(path):
    data=load_all(path)
    item=ItemDef(id="research_item",display_name="Synthetic item",is_component=False,
                 category="advanced",effect_id=ITEM)
    registry=ItemRegistry({**data.items,item.id:item},data.config.max_items_per_unit)
    base=data.champions["TFT17_Kindred"]
    target_base=data.champions["TFT17_Poppy"]
    champ=replace(base,traits=(),ability=AbilityDef("Synthetic spell","mana",ABILITY),
        stats=replace(base.stats,health=(1000.,)*3,attack_damage=(100.,)*3,attack_speed=1.,
            attack_range=1,crit_chance=0.,crit_damage=1.,starting_mana=0.,max_mana=25.,mana_per_attack=10.))
    dummy=replace(target_base,traits=(),ability=None,
        stats=replace(target_base.stats,health=(1e6,)*3,armor=0.,magic_resist=0.,
            attack_damage=(0.,)*3,attack_speed=.01,starting_mana=0.,max_mana=1e6,
            mana_per_attack=0.,crit_chance=0.))
    dt=data.config.combat.tick_seconds
    ticks=round(10/dt)
    assert isclose(ticks*dt,10)
    cfg=replace(data.config.combat,max_duration_seconds=(ticks-.5)*dt,
                sudden_death_start_seconds=110,mana_lock_seconds=.5)
    summaries=[]
    for equipped in (False,True):
        actor=UnitInstance(champ,1,[item] if equipped else [],registry=registry)
        target=UnitInstance(dummy,1,registry=registry)
        board=Board()
        place_team([actor],[(0,3)],team=0,board=board)
        place_team([target],[(0,3)],team=1,board=board)
        sim=CombatSimulator([actor],[target],data,seed=11,board=board,config=cfg)
        result=sim.run()
        assert result.ticks==ticks and isclose(result.duration,10)
        assert actor.alive and target.alive
        assert sim.damage_dealt.get(target.uid,0)==0
        hits=casts=passives=0
        mana=expected_damage=0.
        overflow=False
        for e in result.log.events:
            if e.actor!=actor.uid:
                continue
            if e.kind==EventKind.DAMAGE and e.target==target.uid:
                via=e.detail["via"]
                if via=="auto":
                    expected=100+20*hits*equipped
                    hits+=1
                elif via=="research_passive":
                    expected=.4*(100+10*hits*equipped)
                    passives+=1
                elif via=="research_cast":
                    expected=.8*(100+10*hits*equipped)
                else:
                    raise AssertionError("unexpected damage source")
                assert isclose(e.detail["hp_lost"],expected,abs_tol=.0011), (via,e.detail["hp_lost"],expected)
                expected_damage+=expected
            elif e.kind==EventKind.MANA:
                assert e.detail["reason"]!="research_locked_attempt"
                mana+=e.detail["amount"]
                assert isclose(e.detail["total"],mana,abs_tol=1e-6)
                overflow |= mana>25
            elif e.kind==EventKind.CAST:
                assert mana>=25
                mana-=25
                casts+=1
            elif e.kind==EventKind.CAST_SKIPPED:
                raise AssertionError("missing ability")
        assert hits==passives and hits>2 and casts>0
        assert overflow, "legacy overflow not exercised"
        assert isclose(actor.current_mana,mana,abs_tol=1e-6)
        assert isclose(actor.derived_stats().attack_damage,100+20*hits*equipped,rel_tol=1e-6)
        assert isclose(actor.derived_stats().ability_power,100+10*hits*equipped,rel_tol=1e-6)
        assert isclose(sim.damage_dealt[actor.uid],expected_damage,rel_tol=1e-6)
        assert isclose(1e6-target.current_hp,expected_damage,rel_tol=1e-6)
        summaries.append({"equipped":equipped,"hits":hits,"casts":casts,"passives":passives,
                          "damage":round(expected_damage,3),"dps":round(expected_damage/10,3),
                          "mana_overflow_observed":overflow,"locked_gain_rejected":True})
    assert summaries[1]["dps"]>summaries[0]["dps"]
    print(json.dumps({"scope":"synthetic_only","summaries":summaries,
                      "product_release_allowed":False,"status":"PASS"},sort_keys=True))

if __name__=="__main__":
    main(sys.argv[1])
