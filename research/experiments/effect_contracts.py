"""Independent effect-contract experiments, not a TFT combat implementation.

All magnitudes and event schedules in the tests are synthetic. The separate
layers are hypotheses to verify, not assertions about Set 19 stacking rules.
"""
from dataclasses import dataclass
from math import isfinite, prod
from fractions import Fraction as F
import unittest


def number(x):
    if type(x) not in (int, float) or not isfinite(x):
        raise ValueError("invalid numeric modifier")
    return x


@dataclass(frozen=True)
class StatLayer:
    flat: float = 0
    additive_ratio: float = 0
    all_source_factor: float = 1

    def __post_init__(self):
        for v in (self.flat, self.additive_ratio, self.all_source_factor):
            number(v)
        if self.all_source_factor < 0:
            raise ValueError("negative factor")


def stat(base, layers, *, stacking):
    """Explicit alternative stacking hypotheses; never select implicitly."""
    base = number(base)
    layers = tuple(layers)
    intermediate = (base + sum(x.flat for x in layers)) * (1 + sum(x.additive_ratio for x in layers))
    if stacking == "multiply":
        factor = prod(x.all_source_factor for x in layers)
    elif stacking == "add_excess":
        factor = 1 + sum(x.all_source_factor - 1 for x in layers)
    else:
        raise ValueError("unresolved stacking convention")
    result = intermediate * factor
    if not isfinite(result) or result < 0:
        raise ValueError("invalid final stat")
    return result


def mana_gain(current, cap, *, normal, crit_bonus, is_crit, locked):
    """Synthetic event contract: lock discards gain, critical bonus is incremental."""
    for v in (current, cap, normal, crit_bonus):
        number(v)
    if not 0 <= current <= cap or cap <= 0 or min(normal, crit_bonus) < 0:
        raise ValueError("invalid mana domain")
    if type(is_crit) is not bool or type(locked) is not bool:
        raise ValueError("explicit event flags required")
    return current if locked else min(cap, current + normal + (crit_bonus if is_crit else 0))


def exact_toy_damage(attacks, crit_probability):
    """Exhaustive probability-state propagation on a deliberately tiny model.

    Each fixed-time attack hits for 10 or 20, grants 2 or 4 mana, and at 6
    mana immediately casts for 30 and resets mana. No cast time/lock/traits.
    Returns exact expected damage, not a general game simulator.
    """
    if type(attacks) is not int or not 0 <= attacks <= 20 or not isinstance(crit_probability,F) or not 0 <= crit_probability <= 1:
        raise ValueError("bounded toy domain")
    states = {(0,0): F(1)}
    for _ in range(attacks):
        nxt = {}
        for (mana, damage), probability in states.items():
            for crit, p in ((False,1-crit_probability),(True,crit_probability)):
                m = mana_gain(mana, 6, normal=2, crit_bonus=2, is_crit=crit, locked=False)
                d = damage + (20 if crit else 10)
                if m == 6:
                    m = 0
                    d += 30
                key = (m,d)
                nxt[key] = nxt.get(key,F(0)) + probability*p
        states = nxt
    assert sum(states.values()) == 1
    return sum(d*p for (_,d),p in states.items())


class Tests(unittest.TestCase):
    def test_all_source_not_damage_amp(self):
        layers = (StatLayer(flat=20), StatLayer(flat=30, all_source_factor=1.2))
        self.assertAlmostEqual(stat(100,layers,stacking="multiply"),180)
        self.assertAlmostEqual(stat(100,layers,stacking="multiply")*.5,90)
        # A non-damage output depending on the same stat also changes.
        self.assertNotEqual(180*.5, 150*.5)

    def test_duplicate_multiplier_hypotheses(self):
        layers = (StatLayer(all_source_factor=1.2),)*2
        self.assertAlmostEqual(stat(100,layers,stacking="multiply"),144)
        self.assertAlmostEqual(stat(100,layers,stacking="add_excess"),140)
        with self.assertRaises(ValueError):
            stat(100,layers,stacking=None)

    def test_mana_lock_crit_cap(self):
        kwargs = dict(normal=2, crit_bonus=2)
        self.assertEqual(mana_gain(1,6,is_crit=True,locked=False,**kwargs),5)
        self.assertEqual(mana_gain(1,6,is_crit=False,locked=False,**kwargs),3)
        self.assertEqual(mana_gain(5,6,is_crit=True,locked=False,**kwargs),6)
        self.assertEqual(mana_gain(5,6,is_crit=True,locked=True,**kwargs),5)

    def test_exact_expected_not_mean_mana(self):
        # Four equiprobable outcomes: 20, 60, 60, 70.
        self.assertEqual(exact_toy_damage(2,F(1,2)),F(105,2))
        # Mean mana per hit is 3 -> a deterministic cast at hit 2.
        self.assertNotEqual(exact_toy_damage(2,F(1,2)),60)
        self.assertEqual(exact_toy_damage(2,F(0)),20)
        self.assertEqual(exact_toy_damage(2,F(1)),70)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            StatLayer(flat=float("nan"))
        with self.assertRaises(ValueError):
            mana_gain(7,6,normal=2,crit_bonus=2,is_crit=True,locked=False)


if __name__ == "__main__":
    unittest.main()
