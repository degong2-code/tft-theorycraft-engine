"""Restricted external clock adapter for the pinned MIT combat core.

Not a game simulator or a replacement for its general tick loop. No movement,
death, crit, dynamic stats, items, periodic effects, or overlapping autos.
The independent reference is used only by the test driver, never for scheduling.
"""
from dataclasses import replace
from fractions import Fraction as F
from heapq import heappop, heappush
from itertools import count
from math import isclose
from pathlib import Path
import json
import sys

from engine import effects
from engine.combat import CombatSimulator, DamageType, EventKind, place_team
from engine.hexgrid import Board
from engine.items import ItemRegistry
from engine.loader import load_all
from engine.schema import AbilityDef
from engine.unit import UnitInstance
from champion_timing_reference import historical, simulate

ID = "research_explicit_clock"


@effects.register(ID, effects.EffectTrigger.ON_ATTACK)
def passive(ctx):
    ctx.sim.deal_damage(ctx.source, ctx.target, ctx.number("passive"),
        DamageType.MAGIC, source_label="research_passive",
        can_crit=False, trigger_effects=False)


@effects.register(ID)
def cast(ctx):
    # Actual upstream cast admission, resource spending and hook dispatch.
    ctx.sim.research_clock.commit_spell()


class Clock:
    def __init__(self, sim, actor, target, scenario, spawn):
        if not F(0) <= spawn <= scenario.cast_effect_delay:
            raise ValueError("spawn must precede impact")
        self.sim, self.actor, self.target = sim, actor, target
        self.s, self.spawn = scenario, spawn
        self.queue, self.seq, self.trace = [], count(), []
        self.now = self.locked_until = F(0)
        self.raw = None
        self.starts = 0
        sim.research_clock = self

    def enqueue(self, time, kind, cycle=None):
        assert time >= self.now
        heappush(self.queue, (time, next(self.seq), kind, cycle))

    def note(self, kind, damage=0, resource=None):
        self.trace.append((self.now, kind, float(damage), resource))

    def ready(self):
        return self.actor.current_mana >= self.s.mana_cost and self.now >= self.locked_until

    def commit_spell(self):
        self.starts += 1
        self.note("cast_start", resource=self.actor.current_mana)
        self.locked_until = self.now + self.s.mana_lock
        # Explicit exact-clock boundary, projected to legacy float time.
        self.actor.mana_locked_until = float(self.locked_until)
        self.enqueue(self.now + self.spawn, "cast_spawn")
        self.enqueue(self.now + self.s.cast_effect_delay, "cast_hit")
        self.enqueue(self.now + self.s.cast_action, "decide")

    def run(self):
        self.enqueue(F(0), "decide")
        while self.queue and self.queue[0][0] <= self.s.duration:
            self.now, _, kind, cycle = heappop(self.queue)
            self.sim.t = float(self.now)
            self.sim.tick_index += 1  # Event index, NOT game tick count.
            assert self.actor.alive and self.target.alive
            if kind == "decide":
                if self.ready():
                    assert self.sim._try_cast(self.actor, self.target)
                else:
                    self.note("attack_start")
                    self.enqueue(self.now + self.s.windup, "launch", self.now)
            elif kind == "launch":
                self.note("launch")
                # Fixed, noncritical launch snapshot; no launch hooks in scope.
                self.raw = self.actor.derived_stats().attack_damage
                self.enqueue(self.now + self.s.flight, "attack_hit", cycle)
            elif kind == "attack_hit":
                before = self.target.current_hp
                old_mana = self.actor.current_mana
                self.sim._land_attack(self.actor, self.target, self.raw,
                    DamageType.PHYSICAL, False)
                assert isclose(before-self.target.current_hp,
                               float(self.s.ad+self.s.passive), abs_tol=1e-6)
                self.note("attack_hit", self.raw)
                self.note("passive_hit", self.s.passive)
                self.note("mana_gain" if self.now >= self.locked_until else "mana_blocked",
                          resource=self.actor.current_mana)
                assert isclose(self.actor.current_mana-old_mana,
                               self.s.mana_per_hit if self.now>=self.locked_until else 0)
                self.enqueue(self.now + self.s.recovery, "attack_ready", cycle)
            elif kind == "attack_ready":
                self.note("attack_ready")
                self.enqueue(self.now if self.ready() else cycle+self.s.period, "decide")
            elif kind == "cast_spawn":
                self.note("cast_spawn")
            elif kind == "cast_hit":
                self.sim.deal_damage(self.actor,self.target,float(self.s.active),
                    DamageType.MAGIC, source_label="research_cast",
                    can_crit=False, trigger_effects=False)
                self.note("cast_hit",self.s.active)
            else:
                raise AssertionError(kind)
        self.sim.t = float(self.s.duration)
        return self.trace


def build(data, scenario, spawn, *, equipped=(), ability_id=ID, seed=11, target_specs=(((0,3),0.,0.),), target_max_health=None, simulator_cls=CombatSimulator, actor_role=None, target_roles=None, ability_params=None):
    registry = ItemRegistry({**data.items, **{item.id:item for item in equipped}},data.config.max_items_per_unit)
    base = data.champions["TFT17_Kindred"]
    target_base = data.champions["TFT17_Poppy"]
    champ = replace(base,role=base.role if actor_role is None else actor_role,traits=(),ability=AbilityDef("Research spell","mana",ability_id,
        params={"passive":float(scenario.passive)} if ability_params is None else dict(ability_params)),
        stats=replace(base.stats,health=(900.,)*3,attack_damage=(float(scenario.ad),)*3,
            attack_speed=float(1/scenario.period),attack_range=4,crit_chance=0.,
            starting_mana=float(scenario.starting_mana),max_mana=float(scenario.mana_cost),
            mana_per_attack=float(scenario.mana_per_hit)))
    dummy = replace(target_base,traits=(),ability=None,
        stats=replace(target_base.stats,health=(1e6,)*3,armor=0.,magic_resist=0.,
            attack_damage=(0.,)*3,attack_speed=.01,starting_mana=0.,
            max_mana=1e6,mana_per_attack=0.,crit_chance=0.))
    actor = UnitInstance(champ,1,list(equipped),registry=registry)
    target_specs=tuple(target_specs)
    if not target_specs or len({slot for slot,_,_ in target_specs})!=len(target_specs):
        raise ValueError('nonempty unique target slots required')
    # Legacy non-DoT dummy default; percent-HP effects MUST supply real maximum HP.
    healths=(1e6,)*len(target_specs) if target_max_health is None else tuple(target_max_health)
    from math import isfinite
    if len(healths)!=len(target_specs) or any(type(h) not in (int,float) or not isfinite(h) or h<=0 for h in healths):
        raise ValueError('positive finite max HP for every target required')
    roles=(dummy.role,)*len(target_specs) if target_roles is None else tuple(target_roles)
    if len(roles)!=len(target_specs):
        raise ValueError("target role length mismatch")
    targets=[UnitInstance(replace(dummy,role=role,stats=replace(dummy.stats,health=(float(h),)*3,armor=armor,magic_resist=mr)),1,registry=registry)
             for (_,armor,mr),h,role in zip(target_specs,healths,roles)]
    target=targets[0]
    board = Board()
    place_team([actor],[(0,3)],team=0,board=board)
    place_team(targets,[slot for slot,_,_ in target_specs],team=1,board=board)
    cfg = replace(data.config.combat,role_mana_per_second={},damage_mana_roles=frozenset(),
        mana_lock_seconds=float(scenario.mana_lock),sudden_death_start_seconds=float(scenario.duration)+100)
    sim = simulator_cls([actor],targets,data,seed=seed,board=board,config=cfg)
    return Clock(sim,actor,target,scenario,spawn)


def canonical(events):
    # The two traces expose same-time observations in different order:
    # upstream grants mana before ability ON_ATTACK. Reference comparison is
    # by complete timestamped multiset, not a claim of tie-order equivalence.
    return sorted((t,k,float(d),r) for t,k,d,r in events if k!="cast_spawn")


def verify(data, name, s, spawn):
    clock = build(data,s,spawn)
    try:
        actual = clock.run()
        # Independent reference is invoked only AFTER execution.
        expected,dps = simulate(s)
        assert canonical(actual)==canonical(expected), name
        sim,actor,target = clock.sim,clock.actor,clock.target
        assert isclose(sim.damage_dealt.get(actor.uid,0),float(dps*s.duration),abs_tol=1e-6)
        assert isclose(1e6-target.current_hp,float(dps*s.duration),abs_tol=1e-6)
        logs = [e for e in sim.log.events if e.actor==actor.uid]
        # Independently inspect real engine log, not merely adapter annotations.
        for kind, via in (("attack_hit","auto"),("passive_hit","research_passive"),("cast_hit","research_cast")):
            got = [(e.t,e.detail["hp_lost"]) for e in logs if e.kind==EventKind.DAMAGE and e.detail["via"]==via]
            want = [(round(float(t),4),round(float(d),3)) for t,k,d,r in expected if k==kind]
            assert got==want, (name,kind,got,want)
        casts = [e for e in logs if e.kind==EventKind.CAST]
        assert [e.t for e in casts]==[round(float(t),4) for t,k,*_ in expected if k=="cast_start"]
        gains = [(e.t,e.detail["total"]) for e in logs if e.kind==EventKind.MANA]
        assert gains==[(round(float(t),4),r) for t,k,d,r in expected if k=="mana_gain"]
        assert not any(e.kind==EventKind.CAST_SKIPPED for e in logs)
        assert sum(e.kind==EventKind.DAMAGE for e in logs)==sum(k in ("attack_hit","passive_hit","cast_hit") for t,k,d,r in expected)
        assert sim.damage_dealt.get(target.uid,0)==0
        assert actor.alive and target.alive
        return {"case":name,"events":len(actual),"reference_events":len(expected),
                "damage":float(dps*s.duration),"dps":float(dps),
                "hits":sum(k=="attack_hit" for _,k,*_ in expected),
                "cast_starts":len(casts),"cast_hits":sum(k=="cast_hit" for _,k,*_ in expected),
                "first_cast_seconds":casts[0].t if casts else None}
    finally:
        clock.sim._dispose_native_levels()


def main(path):
    data=load_all(path)
    s=historical()
    first=F(47,7)
    impact=first+s.cast_effect_delay
    cases=[("historical_10",s),("historical_20",historical(20)),
           ("historical_30",historical(30)),
           ("published_delta_only",replace(s,passive=F(50))),
           ("earlier_cast",replace(s,recovery=F(0))),
           ("before_first_hit",replace(s,duration=F(".5"))),
           ("cast_boundary",replace(s,duration=first)),
           ("before_cast_impact",replace(s,duration=impact-F(1,10000))),
           ("on_cast_impact",replace(s,duration=impact)),
           ("long_flight",replace(s,cast_effect_delay=F(3))),
           ("overflow_and_lock",replace(s,starting_mana=48,mana_lock=F(3))),
           ("faster_cadence_hypothesis",replace(s,period=F(1),windup=F(".28"),recovery=F(".3"),cast_action=F(".56"),mana_lock=F(".56"))),
           ("longer_auto_flight_hypothesis",replace(s,flight=F(".34"))),
           ("instant_cast_impact",replace(s,cast_effect_delay=F(0)))]
    rows=[verify(data,name,sc,min(F(".3183"),sc.cast_effect_delay)) for name,sc in cases]
    print(json.dumps({"scope":"historical_hypothesis_only","cases":len(rows),
        "rows":rows,"reference_trace_match":True,"product_release_allowed":False,
        "status":"PASS"},sort_keys=True))


if __name__=="__main__":
    main(sys.argv[1])
