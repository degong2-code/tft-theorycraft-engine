"""Patch-anchor audit. Evidence only, never authorizes a live build or mutates data."""
from dataclasses import dataclass
from math import isfinite
import json
import unittest
import sys
from pathlib import Path


@dataclass(frozen=True)
class Anchor:
    entity: str
    field: str
    unit: str
    before: tuple
    after: tuple


# Small factual samples from official 19.2 notes, not a complete patch manifest.
# Ratios represented as fractions; AP coefficient represented as damage at 100 AP.
ANCHORS = (
    Anchor("Ziggs", "on_hit_magic", "damage_at_100_ap", (37, 56, 84), (33, 50, 75)),
    Anchor("Ashe", "arrow_on_hit_effectiveness", "fraction", (.6,), (.45,)),
    Anchor("Graves", "bullet_on_hit_effectiveness", "fraction", (.6,), (.4,)),
    Anchor("Aphelios", "base_ad", "damage", (60,), (65,)),
)


def numeric_tuple(value):
    if not isinstance(value, (tuple, list)) or not value:
        return None
    if any(type(x) not in (int, float) or not isfinite(x) for x in value):
        return None
    return tuple(value)


def compare(anchor, observation):
    if observation is None:
        return "MISSING"
    if not isinstance(observation, dict) or observation.get("unit") != anchor.unit:
        return "UNIT_OR_SCHEMA_MISMATCH"
    val = numeric_tuple(observation.get("values"))
    if val is None or len(val) != len(anchor.after):
        return "UNIT_OR_SCHEMA_MISMATCH"
    if val == anchor.after:
        return "MATCHES_TARGET_FIELD"
    if val == anchor.before:
        return "MATCHES_PREVIOUS_FIELD"
    return "CONFLICT"


def audit(observations, *, set_number, mode, build):
    # Field matches do not prove the entire dataset is current.
    rows = {f"{a.entity}.{a.field}": compare(a, observations.get(f"{a.entity}.{a.field}"))
            for a in ANCHORS}
    return {"set_number": set_number, "mode": mode, "reported_build": build,
            "fields": rows, "anchor_match_count": sum(x == "MATCHES_TARGET_FIELD" for x in rows.values()),
            "scope_matches": set_number == 19 and mode == "standard",
            "live_verified": False, "complete_patch": False, "product_release_allowed": False}


def example(version):
    return {f"{a.entity}.{a.field}": {"unit": a.unit, "values": list(getattr(a, version))}
            for a in ANCHORS}


class Tests(unittest.TestCase):
    def test_previous(self):
        self.assertEqual(set(audit(example("before"), set_number=19, mode="standard", build="old")["fields"].values()), {"MATCHES_PREVIOUS_FIELD"})

    def test_matching_subset_not_release(self):
        result = audit(example("after"), set_number=19, mode="standard", build="candidate")
        self.assertEqual(result["anchor_match_count"], 4)
        self.assertFalse(result["product_release_allowed"])
        self.assertFalse(result["live_verified"])

    def test_partial(self):
        obs = example("after")
        del obs["Ziggs.on_hit_magic"]
        obs["Ashe.arrow_on_hit_effectiveness"]["values"] = [45]
        obs["Graves.bullet_on_hit_effectiveness"]["unit"] = "percent"
        obs["Aphelios.base_ad"]["values"] = [True]
        self.assertEqual(list(audit(obs, set_number=19, mode="standard", build=None)["fields"].values()),
                         ["MISSING", "CONFLICT", "UNIT_OR_SCHEMA_MISMATCH", "UNIT_OR_SCHEMA_MISMATCH"])

    def test_wrong_shape(self):
        for v in ([33,50], ["33",50,75], [float("nan"),50,75], 33):
            self.assertEqual(compare(ANCHORS[0], {"unit": "damage_at_100_ap", "values": v}), "UNIT_OR_SCHEMA_MISMATCH")

    def test_wrong_scope(self):
        for s,m in [(18,"standard"), (19,"double_up"), (19,"pbe")]:
            self.assertFalse(audit(example("after"), set_number=s, mode=m, build="candidate")["scope_matches"])


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Tests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():
        raise SystemExit(1)
    if len(sys.argv) != 2:
        raise SystemExit("Supply a field observation JSON file")
    evidence = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    assert evidence["scope"] == "historical_observations_not_live"
    for snapshot in evidence["snapshots"]:
        result = audit(snapshot["observations"], set_number=evidence["set_number"],
                       mode=evidence["mode"], build=snapshot["build"])
        assert set(result["fields"].values()) == {"MATCHES_PREVIOUS_FIELD"}, result
        print(json.dumps(result, sort_keys=True))
    print("PASS: historical snapshot anchors are stale for the published 19.2 fields")
