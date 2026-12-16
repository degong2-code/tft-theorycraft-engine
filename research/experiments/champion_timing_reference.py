"""Restricted historical timing hypothesis, not a live TFT simulator.

One stationary attacker/target, fixed AS, no crit/resists/traits/items/regen.
Independent timing reference for auditing the reusable MIT combat core.
All times use Fraction; the observation labels do not imply game verification.
"""
from dataclasses import dataclass, replace
from fractions import Fraction as F
import json
import unittest


@dataclass(frozen=True)
class Scenario:
    duration: F
    period: F
    windup: F
    flight: F
    recovery: F
    cast_action: F
    cast_effect_delay: F
    mana_lock: F
    starting_mana: int
    mana_cost: int
    mana_per_hit: int
    ad: F
    passive: F
    active: F

    def __post_init__(self):
        times = (self.duration,self.period,self.windup,self.flight,self.recovery,
                 self.cast_action,self.cast_effect_delay,self.mana_lock)
        if any(type(t) is not F or t<0 for t in times):
            raise ValueError("explicit nonnegative rational times required")
        if not self.duration or not self.period or not self.cast_action:
            raise ValueError("nonpositive duration/cadence")
        if self.windup+self.flight+self.recovery>self.period:
            raise ValueError("overlapping attack cycle outside reference scope")
        if any(type(x) is not int or x<0 for x in (self.starting_mana,self.mana_cost,self.mana_per_hit)) or not self.mana_cost:
            raise ValueError("invalid resource")
        if any(type(x) is not F or x<0 for x in (self.ad,self.passive,self.active)):
            raise ValueError("invalid damage")


def simulate(s):
    """Explicit convention: attacks recover before casting, overflow retained.

    Committed cast impact may occur after action unlock. No damage after horizon.
    At equal times, earlier scheduled events precede later scheduled events.
    No target death, no proc recursion, no dynamic AS or in-flight overlap.
    """
    events=[]
    mana=s.starting_mana
    locked_until=F(0)
    now=F(0)
    def emit(t,kind,damage=F(0),resource=None):
        if t<=s.duration:
            events.append((t,kind,damage,resource))
    while now<=s.duration:
        if now>=locked_until and mana>=s.mana_cost:
            mana-=s.mana_cost
            emit(now,"cast_start",resource=mana)
            emit(now+s.cast_effect_delay,"cast_hit",s.active)
            locked_until=now+s.mana_lock
            now+=s.cast_action
            continue
        start=now
        hit=start+s.windup+s.flight
        emit(start,"attack_start")
        emit(start+s.windup,"launch")
        if hit>s.duration:
            break
        emit(hit,"attack_hit",s.ad)
        emit(hit,"passive_hit",s.passive)
        if hit>=locked_until:
            mana+=s.mana_per_hit
            emit(hit,"mana_gain",resource=mana)
        else:
            emit(hit,"mana_blocked",resource=mana)
        ready=hit+s.recovery
        emit(ready,"attack_ready")
        # A ready cast interrupts the remaining ordinary attack interval.
        now=ready if mana>=s.mana_cost and ready>=locked_until else start+s.period
    events.sort(key=lambda e:e[0])
    damage=sum((e[2] for e in events),F(0))
    return events,damage/s.duration


def historical(duration=10):
    # 2-star historical observations. 0.57 is combined attack-start-to-hit
    # delay from TFTraits; splitting as .40 + .17 is a hypothesis, NOT a
    # measured projectile speed or distance. Crit is deliberately disabled.
    # .8 cast damage delay is an explicit scenario hypothesis, not a known fact.
    return Scenario(F(duration),F(10,7),F(".40"),F(".17"),F(".43"),
                    F(".8"),F(".8"),F(".8"),0,50,10,F(15),F(56),F(235))


def summary(s):
    ev,dps=simulate(s)
    casts=[t for t,k,*_ in ev if k=="cast_start"]
    return {"hits":sum(k=="attack_hit" for _,k,*_ in ev),
            "cast_starts":len(casts),"cast_hits":sum(k=="cast_hit" for _,k,*_ in ev),
            "first_cast_seconds":float(casts[0]) if casts else None,
            "damage":float(dps*s.duration),"dps":float(dps)}


class Tests(unittest.TestCase):
    def test_first_cast_independent(self):
        s=historical()
        ev,dps=simulate(s)
        self.assertEqual([t for t,k,*_ in ev if k=="cast_start"][0],F(47,7))
        self.assertEqual([t for t,k,*_ in ev if k=="attack_hit"][:5],
                         [F(10*i,7)+F(".57") for i in range(5)])
        self.assertEqual(dps,F("73.2"))
        self.assertEqual(summary(s)["hits"],7)

    def test_patch_hypothesis_changes_only_passive(self):
        s=historical()
        a,da=simulate(s)
        b,db=simulate(replace(s,passive=F(50)))
        self.assertEqual([(t,k,r) for t,k,d,r in a],[(t,k,r) for t,k,d,r in b])
        self.assertEqual(da-db,F("4.2"))

    def test_exact_horizon(self):
        s=historical()
        start=F(47,7)
        hit=start+F(".8")
        self.assertEqual(summary(replace(s,duration=start))["cast_starts"],1)
        self.assertEqual(summary(replace(s,duration=hit-F(1,10000)))["cast_hits"],0)
        self.assertEqual(summary(replace(s,duration=hit))["cast_hits"],1)

    def test_delayed_effect_after_unlock(self):
        s=replace(historical(),cast_effect_delay=F(3))
        self.assertEqual(summary(s)["cast_hits"],1)
        self.assertEqual(summary(replace(s,duration=F(9)))["cast_hits"],0)

    def test_overflow_and_lock(self):
        s=replace(historical(),starting_mana=48,mana_lock=F(3))
        ev,_=simulate(s)
        self.assertEqual(next(r for t,k,d,r in ev if k=="cast_start"),8)
        self.assertTrue(any(k=="mana_blocked" for t,k,d,r in ev))

    def test_distinct_timing_hypotheses(self):
        s=historical()
        earlier=replace(s,recovery=F(0))
        self.assertEqual(summary(earlier)["first_cast_seconds"],float(F(40,7)+F(".57")))
        self.assertNotEqual(summary(earlier)["first_cast_seconds"],summary(s)["first_cast_seconds"])
        with self.assertRaises(ValueError):
            replace(s,flight=F(2))

    def test_no_damage_after_end(self):
        ev,dps=simulate(replace(historical(),duration=F(".5")))
        self.assertEqual(dps,0)
        self.assertFalse(any(k=="attack_hit" for t,k,d,r in ev))


if __name__=="__main__":
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    if not result.wasSuccessful():
        raise SystemExit(1)
    for seconds in (10,20,30):
        s=historical(seconds)
        print(json.dumps({"scope":"historical_hypothesis_only","seconds":seconds,
            "baseline":summary(s),"published_delta_only":summary(replace(s,passive=F(50))),
            "early_cast_hypothesis":summary(replace(s,recovery=F(0))),
            "product_release_allowed":False},sort_keys=True))
