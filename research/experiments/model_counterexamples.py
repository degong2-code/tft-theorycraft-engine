"""Synthetic, independent counterexamples; no TFT game constants or external code."""
from itertools import product
from math import log, isclose


def fixed_dps(events, end):
    return sum(damage for time, damage in events if time <= end) / end


def mean_end_time_dps(events, start, end):
    # Integral of cumulative damage / t, averaged over uniform fight end times.
    return sum(damage * log(end / max(time, start)) for time, damage in events if time <= end) / (end - start)


def expected_two_hit_damage():
    # Synthetic: independent 50% crit; crit doubles damage; first crit buffs second hit by 20%.
    return sum((100 * (1 + c1) + 100 * (1 + c2) * (1 + .2 * c1)) / 4 for c1, c2 in product((0, 1), repeat=2))


def test():
    early, late = [(0, 100)], [(25, 150)]
    a, b = fixed_dps(early, 30), fixed_dps(late, 30)
    c, d = mean_end_time_dps(early, 20, 30), mean_end_time_dps(late, 20, 30)
    assert a < b and c > d, 'Different objectives must reverse this ranking'
    print(f'fixed 30s: early={a:.6f}, late={b:.6f}; mean end time 20-30s: early={c:.6f}, late={d:.6f}')
    exact = expected_two_hit_damage()
    # A deterministic proc accumulator reaches one crit only on the second hit;
    # a buff defined to affect only subsequent hits never affects these two hits.
    surrogate = 2 * 150
    assert isclose(exact, 315) and isclose(surrogate, 300)
    print(f'critical-trigger example: exact={exact:.6f}, deterministic surrogate={surrogate:.6f}, error={(surrogate/exact-1)*100:.6f}%')
    print('PASS: 2 synthetic model counterexamples (not a TFT engine test)')


if __name__ == '__main__':
    test()
