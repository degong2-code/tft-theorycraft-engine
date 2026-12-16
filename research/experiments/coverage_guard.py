"""Research coverage guard: implementation presence is NOT game verification."""
from dataclasses import dataclass
import unittest


@dataclass(frozen=True)
class Assessment:
    state: str
    reason: str


def assess_catalog(items, has_handler):
    """Only checks declared identifiers. Explicit null is not proof of completeness."""
    result = {}
    for item in items:
        if item.effect_id is None:
            result[item.id] = Assessment("NO_DECLARED_HOOK", "Data may omit effects; review required")
        elif has_handler(item.effect_id, params=item.params):
            result[item.id] = Assessment("HANDLER_PRESENT", "Semantics and parameters unverified")
        else:
            result[item.id] = Assessment("MISSING_HANDLER", item.effect_id)
    return result


def gate(candidates, item_assessments, scenario, *, verified_build=False):
    """Return counts and blockers; never infer verification from handler presence."""
    candidates = tuple(candidates)
    missing = set()
    unverified = set()
    blocked = 0
    for ids in candidates:
        bad = False
        for i in ids:
            a = item_assessments.get(i)
            if a is None or a.state == "MISSING_HANDLER":
                missing.add(i)
                bad = True
            elif a.state != "VERIFIED":
                unverified.add(i)
        blocked += bad
    allowed = bool(candidates) and not missing and not unverified and scenario.state == "VERIFIED" and verified_build is True
    return {"candidates": len(candidates), "missing_handler_candidates": blocked,
            "missing_item_ids": sorted(missing), "unverified_item_ids": sorted(unverified),
            "scenario_state": scenario.state, "verified_build": verified_build,
            "global_optimum_allowed": allowed}


class Tests(unittest.TestCase):
    def test_missing_and_duplicates(self):
        c = gate([("a","a"),("a","b"),("b","b")],
                 {"a": Assessment("VERIFIED","test"), "b": Assessment("MISSING_HANDLER","x")},
                 Assessment("VERIFIED","test"), verified_build=True)
        self.assertEqual(c["missing_handler_candidates"],2)
        self.assertFalse(c["global_optimum_allowed"])

    def test_no_silent_null(self):
        self.assertFalse(gate([("a",)],{"a":Assessment("NO_DECLARED_HOOK","test")},
                              Assessment("VERIFIED","test"), verified_build=True)["global_optimum_allowed"])

    def test_present_is_not_verified(self):
        self.assertFalse(gate([("a",)],{"a":Assessment("HANDLER_PRESENT","test")},
                              Assessment("VERIFIED","test"), verified_build=True)["global_optimum_allowed"])

    def test_scenario_and_build(self):
        for scenario, build in [(Assessment("UNVERIFIED","x"), True),(Assessment("VERIFIED","x"),False)]:
            self.assertFalse(gate([()],{},scenario,verified_build=build)["global_optimum_allowed"])

    def test_positive_synthetic_contract(self):
        self.assertTrue(gate([("a",)],{"a":Assessment("VERIFIED","synthetic")},
                             Assessment("VERIFIED","synthetic"),verified_build=True)["global_optimum_allowed"])
        self.assertFalse(gate([],{},Assessment("VERIFIED","synthetic"),verified_build=True)["global_optimum_allowed"])


if __name__ == "__main__":
    unittest.main()
