"""Engine-independent exhaustive loadout search. Research contract, not a live optimizer."""
from collections import Counter
from itertools import combinations_with_replacement, product
from math import isfinite
from statistics import mean
import unittest


def loadouts(catalog, slots, fixed, legal, *, ordered=False, slot_cost=None):
    """Exact occupied slots; fixed is a multiset, not fixed positions. Legal returns bool."""
    catalog, fixed = tuple(sorted(catalog)), tuple(fixed)
    if len(set(catalog)) != len(catalog) or any(not isinstance(i, str) or not i for i in catalog):
        raise ValueError("catalog must contain unique nonempty string IDs")
    if type(slots) is not int or not 0 <= slots <= 3 or len(fixed) > slots:
        raise ValueError("invalid slot count")
    if any(i not in catalog for i in fixed):
        raise ValueError("unknown fixed item")
    required = Counter(fixed)
    costs={i:1 if slot_cost is None else slot_cost(i) for i in catalog}
    if any(type(v) is not int or not 1<=v<=3 for v in costs.values()):
        raise ValueError("invalid occupied slot cost")
    if sum(costs[i] for i in fixed)>slots:
        raise ValueError("fixed loadout exceeds occupied slots")
    lengths=(slots,) if all(v==1 for v in costs.values()) else range(slots+1)
    return tuple(ids for k in lengths
        for ids in (product(catalog,repeat=k) if ordered else combinations_with_replacement(catalog,k))
        if sum(costs[i] for i in ids)==slots and not (required-Counter(ids)) and legal(ids))


def rank(candidates, seeds, evaluate):
    """Every candidate receives every listed seed. Result is sample ranking only."""
    candidates, seeds = tuple(candidates), tuple(seeds)
    if not candidates or not seeds or len(set(seeds)) != len(seeds) or len(set(candidates)) != len(candidates):
        raise ValueError("empty/duplicate candidate or seed")
    rows = []
    for ids in candidates:
        samples = tuple(evaluate(ids, seed) for seed in seeds)
        if any(type(x) not in (float, int) or not isfinite(x) or x < 0 for x in samples):
            raise ValueError("invalid DPS; no silent fallback")
        rows.append((ids, mean(samples), samples))
    return sorted(rows, key=lambda row: (-row[1], row[0]))


def compare(best, selected):
    if any(type(x) not in (int, float) or not isfinite(x) or x < 0 for x in (best, selected)):
        raise ValueError("invalid DPS")
    # Signed loss accommodates comparing against a constrained sample optimum.
    return {"loss_dps": best-selected, "loss_pct": 100*(best-selected)/best if best else None,
            "efficiency_pct": 100*selected/best if best else None}


class ContractTests(unittest.TestCase):
    def legal(self, ids):
        return ids.count("u") <= 1

    def test_all_slots(self):
        self.assertEqual([len(loadouts(("a","b","u"), k, (), self.legal)) for k in range(4)], [1,3,5,7])

    def test_fixed_multiset(self):
        self.assertEqual(loadouts(("a","b","u"), 3, ("a","a"), self.legal),
                         (("a","a","a"),("a","a","b"),("a","a","u")))
        self.assertEqual(loadouts(("a","b","u"), 3, ("u","u"), self.legal), ())

    def test_ordered(self):
        self.assertEqual(len(loadouts(("a","b"), 3, ("a","b"), self.legal, ordered=True)), 6)

    def test_variable_occupied_slots(self):
        cost=lambda i:3 if i=="special" else 1
        pool=("a","b","special")
        self.assertEqual(set(loadouts(pool,3,(),lambda _:True,slot_cost=cost)),
                         {("a","a","a"),("a","a","b"),("a","b","b"),("b","b","b"),("special",)})
        self.assertEqual(loadouts(pool,3,("special",),lambda _:True,slot_cost=cost),(("special",),))
        self.assertEqual(len(loadouts(pool,3,(),lambda _:True,ordered=True,slot_cost=cost)),9)
        with self.assertRaises(ValueError):
            loadouts(pool,2,("special",),lambda _:True,slot_cost=cost)
        for bad in (0,4,True,1.5):
            with self.assertRaises(ValueError):
                loadouts(pool,3,(),lambda _:True,slot_cost=lambda _:bad)

    def test_synergy_not_pruned(self):
        candidates = loadouts(("a","b","c"), 3, (), self.legal)
        def calc(ids, seed):
            return 100 if set(ids) == {"a","b","c"} else 20*ids.count("a")
        rows = rank(candidates, (1,2), calc)
        self.assertEqual(rows[0][0], ("a","b","c"))
        self.assertEqual(compare(100,60), {"loss_dps":40,"loss_pct":40,"efficiency_pct":60})

    def test_errors_and_zero(self):
        for slots, fixed in [(4,()), (1,("a","a")), (1,("x",))]:
            with self.assertRaises(ValueError):
                loadouts(("a",), slots, fixed, self.legal)
        with self.assertRaises(ValueError):
            rank((("a",),), (1,), lambda *_: float("nan"))
        self.assertIsNone(compare(0,0)["loss_pct"])


if __name__ == "__main__":
    unittest.main()
