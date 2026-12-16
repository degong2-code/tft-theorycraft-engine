"""Audit22: mechanism-first declarative adapter, not a new combat engine.

Strict bounded schema. Reuse the native stat/HP/mana/status/attack core.
The old item-specific reference stays independent for migration parity.
Only the declared finite-survival, noncritical, fixed-target scope is admitted.
"""
from dataclasses import fields,replace
from fractions import Fraction as F
from pathlib import Path
from math import isclose,isfinite,prod
import json
import sys
from engine import effects
from engine.combat import DamageType,EventKind
from engine.loader import load_all
from engine.schema import ItemDef
from engine.native_stats import NativeStatModifier
from engine.unit import StatusEffect
from engine.stats import StatBonuses
from engine.items import ItemRegistry,ItemError
from champion_timing_reference import Scenario
from historical_item_slice import permanent
from burn_slice import BurnClock,verify,SPECS
from projectile_slice import timeline,HP
from loadout_search import loadouts

EFFECT="research_composed_effect"
RULE_FIELDS={
    "start_ap_multiplier":{"kind","factor"},
    "start_stat_multiplier":{"kind","stat","factor","stacking"},
    "mana_gain_multiplier":{"kind","factor"},
    "initial_mana":{"kind","amount"},
    "role_stats":{"kind","roles","matching","otherwise"},
    "target_role_amp":{"kind","roles","factor"},
    "event_stat_stack":{"kind","event","stats","cap","duration"},
    "threshold_shield":{"kind","fraction","shield_fraction"},
    "precision":{"kind","extra_crit_damage"},
    "periodic_stat":{"kind","stat","amount","interval"},
    "attack_mana":{"kind","normal","critical"},
    "mr_shred":{"kind","percent","duration"},
    "armor_shred":{"kind","percent","duration"},
    "burn_wound":{"kind","percent","duration","wound","label"}}
STAT_FIELDS={"health","attack_damage_pct","ability_power","mana_regen","attack_speed_pct","damage_amp","crit_chance","armor","magic_resist"}
SUPPORTED_PERIODIC={"ability_power","attack_speed_pct"}
CONDITIONAL_STATS={"attack_damage_pct","ability_power","armor","magic_resist","attack_speed_pct","damage_amp"}
STACK_EVENTS={"attack_landed","damage_received","critical_packet"}
ROLES={"Tank","Fighter","Marksman","Caster","Assassin","Specialist"}
MULTIPLIER_ATTRIBUTES={"attack_damage":"AttackDamage","ability_power":"AbilityPower","max_health":"HealthMax"}

def number(value,*,positive=False,max_value=None):
    if type(value) not in (float,int) or not isfinite(value) or value<0 or (positive and value==0) or (max_value is not None and value>max_value):
        raise ValueError("unsupported magnitude")
    return value

def check_stats(stats):
    if type(stats) is not dict or not stats or set(stats)-CONDITIONAL_STATS:
        raise ValueError("unsupported conditional stats")
    for v in stats.values():
        number(v)

def check_roles(roles):
    if type(roles) is not list or not roles or any(type(x) is not str or x not in ROLES for x in roles) or len(set(roles))!=len(roles):
        raise ValueError("unsupported role selector")

def compile_item(row):
    if set(row)!={"id","name","stats","rules"} or any(type(row[x]) is not str or not row[x] for x in ("id","name")):
        raise ValueError("unknown/missing item fields")
    if type(row["stats"]) is not dict or set(row["stats"])-STAT_FIELDS or type(row["rules"]) is not list:
        raise ValueError("unsupported stat or rules")
    for k,v in row["stats"].items():
        number(v,max_value=1 if k=="crit_chance" else None)
    rules=[]
    for r in row["rules"]:
        if type(r) is not dict or r.get("kind") not in RULE_FIELDS or (set(r)!=RULE_FIELDS[r["kind"]] and not (r["kind"]=="event_stat_stack" and set(r)==RULE_FIELDS[r["kind"]]|{"capstone"})):
            raise ValueError("unknown/missing effect fields")
        kind=r["kind"]
        if kind=="periodic_stat":
            if r["stat"] not in SUPPORTED_PERIODIC:
                raise ValueError("unsupported periodic stat")
            number(r["amount"],positive=True);number(r["interval"],positive=True)
            if F(str(r["interval"]))<F(1,4):
                raise ValueError("period below supported resolution")
        elif kind=="start_ap_multiplier":
            if number(r["factor"],positive=True)<1:
                raise ValueError("unsupported AP factor")
        elif kind in ("start_stat_multiplier","mana_gain_multiplier"):
            if number(r["factor"],positive=True,max_value=4)<1:
                raise ValueError("unsupported multiplier")
            if kind=="start_stat_multiplier" and (r["stat"] not in MULTIPLIER_ATTRIBUTES or r["stacking"] not in ("additive","compound")):
                raise ValueError("unsupported stat multiplier contract")
        elif kind=="role_stats":
            check_roles(r["roles"])
            check_stats(r["matching"]);check_stats(r["otherwise"])
        elif kind=="target_role_amp":
            check_roles(r["roles"])
            if number(r["factor"],positive=True,max_value=4)<1:
                raise ValueError("unsupported amp factor")
        elif kind=="event_stat_stack":
            events=r["event"] if type(r["event"]) is list else [r["event"]]
            if not events or any(type(x) is not str or x not in STACK_EVENTS for x in events) or len(set(events))!=len(events):
                raise ValueError("unsupported stack event")
            if "capstone" in r:
                check_stats(r["capstone"])
                if r["duration"] is not None:
                    raise ValueError("timed capstone lifecycle not supported")
            check_stats(r["stats"])
            if type(r["cap"]) is not int or not 1<=r["cap"]<=100:
                raise ValueError("unsupported stack cap")
            if r["duration"] is not None:
                number(r["duration"],positive=True)
                if F(str(r["duration"]))<F(1,4):
                    raise ValueError("unsupported stack duration")
        elif kind=="threshold_shield":
            number(r["fraction"],positive=True,max_value=1)
            number(r["shield_fraction"],positive=True,max_value=1)
        elif kind=="initial_mana":
            number(r["amount"],max_value=1000)
        elif kind=="precision":
            number(r["extra_crit_damage"],max_value=1)
        elif kind=="attack_mana":
            number(r["normal"]);number(r["critical"])
        elif kind in ("mr_shred","armor_shred"):
            number(r["percent"],positive=True,max_value=100);number(r["duration"],positive=True)
        elif kind=="burn_wound":
            number(r["percent"],positive=True,max_value=100);number(r["wound"],max_value=100)
            number(r["duration"],positive=True)
            if type(r["label"]) is not str or not r["label"]:
                raise ValueError("missing source label")
        rules.append(dict(r))
    # Single shared MR status per item index; reject ambiguous multi-writers.
    if any(sum(r["kind"]==kind for r in rules)>1 for kind in ("mr_shred","armor_shred","precision")):
        raise ValueError("multiple shred writers per item unsupported")
    return ItemDef(id=row["id"],display_name=row["name"],is_component=False,category="advanced",
        stats=dict(row["stats"]),params={"rules":tuple(rules),"NativeItemStats":{
            "ManaMultiplier":prod(r["factor"] for r in rules if r["kind"]=="mana_gain_multiplier")}},effect_id=EFFECT)

def selected(ctx,kind):
    return [(i,r) for i,r in enumerate(ctx.params["rules"]) if r["kind"]==kind]

@effects.register(EFFECT,effects.EffectTrigger.ON_COMBAT_START)
def start_effects(ctx):
    for _,r in selected(ctx,"role_stats"):
        bonuses=r["matching"] if ctx.source.champion.role in r["roles"] else r["otherwise"]
        ctx.source.add_status(StatusEffect("research_role_stats",bonuses=StatBonuses(dict(bonuses))))
    for _,r in selected(ctx,"precision"):
        effects._grant_precision(replace(ctx,params={**dict(ctx.params),"ExtraPrecisionCritDamage":r["extra_crit_damage"]}))
    for r in ctx.params["rules"]:
        if r["kind"] not in ("start_ap_multiplier","start_stat_multiplier"):
            continue
        # Legacy AP rule is just an alias for the same native primitive.
        stat=r.get("stat","ability_power")
        operation="MultiplyCompound" if r.get("stacking")=="compound" else "MultiplyAdditive"
        before=ctx.source.derived_stats().max_health if stat=="max_health" else None
        ctx.source.add_status(StatusEffect("research_permanent_item",native_modifiers=(
            NativeStatModifier(MULTIPLIER_ATTRIBUTES[stat],operation,1,r["factor"],
                attribute_owner="TFTDamageAttributes"),)))
        if before is not None:
            # Combat-start full-health admission only; never a midfight heal rule.
            ctx.source.current_hp+=ctx.source.derived_stats().max_health-before

@effects.register(EFFECT,effects.EffectTrigger.PERIODIC)
def periodic_effects(ctx):
    clock=ctx.sim.research_clock
    for i,r in selected(ctx,"periodic_stat"):
        interval=F(str(r["interval"]))
        if clock.now<interval or clock.now%interval:
            continue
        key=f"research_periodic_{i}"
        if r["stat"]=="ability_power":
            if effects._item_once(ctx,f"{key}_{clock.now//interval}"):
                permanent(ctx,"AddBase",r["amount"]/100)
        else:
            before={id(s) for s in ctx.source.status_effects}
            effects._stack_per_interval_value(ctx,key,r["amount"],r["stat"],float(interval),first_tick_after_interval=True)
            for status in ctx.source.status_effects:
                if id(status) not in before:
                    clock.owned.append((status,clock.s.duration+1))

@effects.register(EFFECT,effects.EffectTrigger.ON_ATTACK)
def attack_effects(ctx):
    for _,r in selected(ctx,"attack_mana"):
        ctx.sim.grant_mana(ctx.source,r["critical"] if ctx.is_crit else r["normal"],reason="research_attack_mana")
    grant_event_stacks(ctx,"attack_landed")

def grant_event_stacks(ctx,event):
    if not ctx.source.alive or ctx.source.current_hp<=0:
        return
    clock=ctx.sim.research_clock
    for i,r in selected(ctx,"event_stat_stack"):
        events=r["event"] if type(r["event"]) is list else [r["event"]]
        if event not in events:
            continue
        key=f"research_event_stack_{i}"
        held=sum(x.source==key and x.item_index==ctx.item_index for x in ctx.source.status_effects)
        if held>=r["cap"]:
            continue
        end=clock.s.duration+1 if r["duration"] is None else clock.now+F(str(r["duration"]))
        status=StatusEffect(key,item_index=ctx.item_index,remaining=float(end-clock.now),
            bonuses=StatBonuses(dict(r["stats"])))
        ctx.source.add_status(status)
        clock.owned.append((status,end))
        clock.schedule(end,"expire")
        if held+1==r["cap"] and "capstone" in r and effects._item_once(ctx,f"{key}_capstone"):
            reward=StatusEffect(key+"_capstone",item_index=ctx.item_index,
                bonuses=StatBonuses(dict(r["capstone"])))
            ctx.source.add_status(reward)
            clock.owned.append((reward,clock.s.duration+1))

@effects.register(EFFECT,effects.EffectTrigger.ON_DAMAGED)
def damage_received(ctx):
    if not ctx.source.alive or ctx.source.current_hp<=0 or ctx.amount<=0:
        return
    grant_event_stacks(ctx,"damage_received")
    for i,r in selected(ctx,"threshold_shield"):
        # Explicit synthetic policy: post-damage health <= threshold, once per
        # physical copy; persistent shield, not a timed/decaying shield.
        if ctx.source.health_fraction<=r["fraction"] and effects._item_once(ctx,f"research_threshold_{i}"):
            ctx.sim.apply_shield(ctx.source,ctx.source.derived_stats().max_health*r["shield_fraction"],
                source_label="research_threshold_shield")

@effects.register(EFFECT,effects.EffectTrigger.ON_CRITICAL_HIT)
def critical_packet(ctx):
    if ctx.is_crit and ctx.amount>0:
        grant_event_stacks(ctx,"critical_packet")

@effects.register(EFFECT,effects.EffectTrigger.DAMAGE_MODIFIER)
def conditional_amp(ctx):
    # Pure read-only hook. Legacy engine multiplies each returned factor.
    if ctx.target is None:
        return None
    return prod(r["factor"] for _,r in selected(ctx,"target_role_amp")
                if ctx.target.champion.role in r["roles"])

@effects.register(EFFECT,effects.EffectTrigger.ON_HIT)
def hit_effects(ctx):
    target=ctx.target
    if target is None or not target.alive or not effects._admit_item_damage_packet(ctx):
        return
    clock=ctx.sim.research_clock
    for r in ctx.params["rules"]:
        if r["kind"]=="burn_wound":
            ctx.sim.apply_burn(ctx.source,target,r["percent"]/100,r["duration"],
                ticks_per_second=1,source_label=r["label"])
            ctx.sim.apply_grievous_wounds(target,r["wound"]/100,r["duration"],source_label=r["label"]+"_wound")
        elif r["kind"] in ("mr_shred","armor_shred"):
            # Existing native resistance hooks own strongest-value projection
            # and per-provider replacement. Preserve distinct resistance types.
            armor=r["kind"]=="armor_shred"
            name,duration=("ArmorReductionPercent","ArmorBreakDuration") if armor else ("MRShred","MRShredDuration")
            handler=effects.last_whisper if armor else effects.void_staff
            handler(replace(ctx,params={**dict(ctx.params),name:r["percent"],duration:r["duration"]}))
            for status in target.status_effects:
                if status.source==r["kind"] and status.provider_uid==ctx.source.uid and status.item_index==ctx.item_index:
                    end=clock.now+F(str(r["duration"]))
                    clock.deadlines[(target.uid,status.item_index,r["kind"])]=(status,end)
                    clock.schedule(end,"expire")

class DeclarativeClock(BurnClock):
    projectile_mode=True
    declarative_mode=True
    event_probe_mode=False
    def __init__(self,data,s,ids,specs,healths,*,definitions,splash_at_100=F(105),actor_role=None,target_roles=None):
        if not self.stochastic_mode and any(definitions[i].stats.get("crit_chance",0) or any(r["kind"]=="precision" for r in definitions[i].params["rules"]) for i in ids):
            raise ValueError("stochastic effects require explicitly supported probability mode")
        self.flight_deadlines={}
        self.max_in_flight=0
        self.splash_at_100=splash_at_100
        advanced=any(r["kind"] in ("threshold_shield","armor_shred") or (r["kind"]=="event_stat_stack" and (r["event"]!="attack_landed" or "capstone" in r or set(r["stats"])&{"damage_amp","attack_speed_pct"})) for i in ids for r in definitions[i].params["rules"])
        if advanced and not self.event_probe_mode:
            raise ValueError("advanced event rules require explicit packet probe scope")
        self.conditional_mode=any(r["kind"] in ("role_stats","target_role_amp","event_stat_stack") for i in ids for r in definitions[i].params["rules"])
        self.amp_rules=any(r["kind"]=="target_role_amp" for i in ids for r in definitions[i].params["rules"])
        self.hit_rules=any(r["kind"] in ("mr_shred","armor_shred","burn_wound","target_role_amp") for i in ids for r in definitions[i].params["rules"])
        # This slice does not admit unknown simultaneous on-hit or stochastic ordering.
        if self.conditional_mode and (self.stochastic_mode or any(r["kind"] in ("mr_shred","armor_shred","burn_wound") for i in ids for r in definitions[i].params["rules"])):
            raise ValueError("conditional rules with stochastic/shred/burn not yet verified")
        super().__init__(data,s,ids,specs,healths,definitions=definitions,actor_role=actor_role,target_roles=target_roles)
        # All item multipliers are installed before these t=0 resource grants.
        # Explicit model choice: starting resource is not a grant, these are.
        for i in ids:
            for r in definitions[i].params["rules"]:
                if r["kind"]=="initial_mana":
                    self.sim.grant_mana(self.actor,r["amount"],reason="research_initial_mana")
    def spell_packet(self,target,raw,label):
        # Zero coefficient means no damage packet, not a zero-damage proc.
        if raw==0:
            return
        self.sim.deal_damage(self.actor,target,raw,DamageType.MAGIC,
            source_label=label,can_crit=self.stochastic_mode,trigger_effects=self.hit_rules)
    def run(self):
        result=super().run()
        assert set(self.flight_deadlines)=={id(p) for p in self.sim.projectiles}
        assert all(t>self.s.duration for t in self.flight_deadlines.values())
        return result

def profile(row):
    wanted={f.name for f in fields(Scenario)}
    if set(row)!=wanted|{"splash_at_100","evidence"}:
        raise ValueError("profile schema mismatch")
    args={k:(F(row[k]) if type(row[k]) is str else row[k]) for k in wanted}
    s=Scenario(**args)
    coefficient=F(row["splash_at_100"])
    if coefficient<0 or type(row["evidence"]) is not str or not row["evidence"]:
        raise ValueError("invalid profile")
    return s,coefficient

def summary(data,s,ids,defs,coefficient=F(105)):
    c=DeclarativeClock(data,s,ids,SPECS,HP,definitions=defs,splash_at_100=coefficient)
    try:
        c.run()
        logs=[e for e in c.sim.log.events if e.actor==c.actor.uid and e.kind==EventKind.DAMAGE]
        return {"total_dps":sum(h-t.current_hp for h,t in zip(HP,c.targets))/float(s.duration),
            "primary_dps":(HP[0]-c.target.current_hp)/float(s.duration),
            "end_as":c.actor.derived_stats().attack_speed,"end_ap":c.actor.derived_stats().ability_power,
            "mana":c.actor.current_mana,"attacks":sum(e.detail["via"]=="auto" for e in logs),
            "casts":sum(e.detail["via"]=="research_cast" for e in logs)}
    finally:
        c.sim._dispose_native_levels()

def main(path):
    content=json.loads(Path(__file__).with_name("mechanism_catalog.json").read_text())
    assert content["schema_version"]==1 and content["scope"]=="historical_19_1c_hypothesis_only"
    defs={k:compile_item(v) for k,v in content["items"].items()}
    data=load_all(path)
    registry=ItemRegistry({**data.items,**{d.id:d for d in defs.values()}},data.config.max_items_per_unit)
    def legal(ids):
        try:
            registry.validate_loadout(tuple(defs[i].id for i in ids))
        except ItemError:
            return False
        return True
    ids_list=tuple(ids for k in range(4) for ids in loadouts(defs,k,(),legal))
    assert len(ids_list)==120
    # Include reversed dual burn order, because dispatch order matters.
    ids_list+=tuple(tuple(reversed(ids)) for ids in ids_list if "red" in ids and "morello" in ids)
    assert len(ids_list)==128
    s,coef=profile(content["profiles"]["ziggs_historical"])
    factory=lambda data,s,ids,specs,hp:DeclarativeClock(data,s,ids,specs,hp,definitions=defs,splash_at_100=coef)
    counts=0
    for seconds in (10,30):
        for ids in ids_list:
            verify(data,replace(s,duration=F(seconds)),ids,SPECS,HP,clock_cls=factory,trace_model=timeline,splash_at_100=coef)
            counts+=1
    # Same displayed stats, different behavior profiles, no champion code.
    results={}
    for key in content["profiles"]:
        p,c=profile(content["profiles"][key])
        results[key]=summary(data,p,("shojin","archangel","guinsoo"),defs,c)
    a,b,c=results.values()
    assert a["total_dps"]!=b["total_dps"]
    assert isclose(a["primary_dps"],c["primary_dps"],abs_tol=.001) and a["total_dps"]>c["total_dps"]
    # Novel item definition: two periodic rules, different intervals, and mana.
    # No new hook or conditional item-ID branch. Test analytically at t=10.
    extra=compile_item({"id":"SYNTHETIC_NEW","name":"Synthetic mixed effect","stats":{},
        "rules":[{"kind":"periodic_stat","stat":"ability_power","amount":10,"interval":2},
                 {"kind":"periodic_stat","stat":"attack_speed_pct","amount":.1,"interval":3},
                 {"kind":"attack_mana","normal":3,"critical":6}]})
    custom=summary(data,s,("custom",),{**defs,"custom":extra})
    assert isclose(custom["end_ap"],150,abs_tol=.001) and isclose(custom["end_as"],.91,abs_tol=1e-6)
    # Fail closed on unknown effect/field/stat/malformed interval.
    bad=[{"kind":"unknown"},{"kind":"periodic_stat","stat":"attack_speed_pct","amount":.1,"interval":0},
         {"kind":"attack_mana","normal":3,"critical":6,"typo":1},
         {"kind":"periodic_stat","stat":"unsupported","amount":1,"interval":1}]
    for rule in bad:
        try:
            compile_item({"id":"BAD","name":"bad","stats":{},"rules":[rule]})
        except ValueError:
            pass
        else:
            raise AssertionError("unsupported rule accepted")
    print(json.dumps({"cases":counts+len(results)+1+len(bad),"parity_cases":counts,
        "profiles":results,"synthetic_composed":custom,"invalid_rejected":len(bad),
        "global_search_blocked":True,"product_release_allowed":False,
        "scope":"declarative_historical_parity_noncritical_only","status":"PASS"},sort_keys=True))

if __name__=="__main__":
    main(sys.argv[1])
