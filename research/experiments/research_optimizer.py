"""Research-only optimizer boundary using the previously tested search and coverage modules."""
from loadout_search import loadouts, rank, compare
from coverage_guard import Assessment, gate
import unittest


def research_search(catalog, slots, fixed, legal, assessments, scenario, seeds, evaluate,
                    selected, *, ordered=False, verified_build=False, complete_catalog=False):
    """All legal candidates generated internally; incomplete inputs block evaluation.

    Even with all evidence flags true, a finite sample ranking is not a proof of
    an expected optimum. This research API deliberately has no product-release path.
    """
    catalog, fixed, selected = tuple(catalog), tuple(fixed), tuple(selected)
    candidates = loadouts(catalog, slots, fixed, legal, ordered=ordered)
    if len(selected) > 3 or any(i not in catalog for i in selected) or not legal(selected):
        raise ValueError("invalid comparison loadout")
    if not ordered:
        selected = tuple(sorted(selected))
    # Also require coverage of the user comparison, even if outside the search constraints.
    coverage = gate(candidates, assessments, scenario, verified_build=verified_build)
    selected_coverage = gate((selected,), assessments, scenario, verified_build=verified_build)
    result = {"search_coverage": coverage, "comparison_coverage": selected_coverage,
              "complete_catalog": complete_catalog is True, "product_release_allowed": False,
              "global_expected_optimum_proven": False}
    if not (complete_catalog is True and coverage["global_optimum_allowed"]
            and selected_coverage["global_optimum_allowed"]):
        return {**result, "status": "BLOCKED_EVIDENCE", "ranking": None, "comparison": None}
    seeds = tuple(seeds)
    rows = rank(candidates, seeds, evaluate)
    selected_row = next((r for r in rows if r[0] == selected), None)
    if selected_row is None:
        selected_row = rank((selected,), seeds, evaluate)[0]
    return {**result, "status": "RESEARCH_SAMPLE_ONLY", "ranking": rows,
            "comparison": compare(rows[0][1], selected_row[1]),
            "selected_in_search": selected in candidates}


class Tests(unittest.TestCase):
    def run_case(self, **override):
        calls = []
        def calc(ids, seed):
            calls.append((ids, seed))
            return 10 + 5*ids.count("a") + ids.count("b") + seed
        args = dict(catalog=("a","b"), slots=3, fixed=(), legal=lambda ids: len(ids)<=3,
                    assessments={x:Assessment("VERIFIED","synthetic test") for x in ("a","b")},
                    scenario=Assessment("VERIFIED","synthetic"), seeds=(1,2), evaluate=calc,
                    selected=("a",), verified_build=True, complete_catalog=True)
        args.update(override)
        return research_search(**args),calls

    def test_all_candidates_and_external_comparison(self):
        r,calls = self.run_case()
        self.assertEqual(r["status"],"RESEARCH_SAMPLE_ONLY")
        self.assertEqual(len(r["ranking"]),4)
        self.assertEqual(len(calls),10)
        self.assertFalse(r["selected_in_search"])
        self.assertAlmostEqual(r["comparison"]["loss_dps"],10)
        self.assertFalse(r["global_expected_optimum_proven"])

    def test_missing_blocks_before_engine(self):
        r,calls = self.run_case(assessments={"a":Assessment("VERIFIED","synthetic")})
        self.assertEqual(r["status"],"BLOCKED_EVIDENCE")
        self.assertIsNone(r["ranking"])
        self.assertEqual(calls,[])

    def test_incomplete_catalog_blocks(self):
        r,calls = self.run_case(complete_catalog=False)
        self.assertEqual(r["status"],"BLOCKED_EVIDENCE")
        self.assertEqual(calls,[])

    def test_selected_coverage_even_outside_constraints(self):
        r,calls = self.run_case(fixed=("a","a","a"), selected=("b",),
                               assessments={"a":Assessment("VERIFIED","synthetic")})
        self.assertEqual(r["status"],"BLOCKED_EVIDENCE")
        self.assertEqual(calls,[])

    def test_fixed_search_signed_loss(self):
        r,calls = self.run_case(fixed=("b","b","b"), selected=("a","a","a"))
        self.assertEqual(r["status"],"RESEARCH_SAMPLE_ONLY")
        self.assertEqual(r["comparison"]["loss_dps"],-12)
        self.assertFalse(r["product_release_allowed"])

    def test_no_candidates(self):
        r,calls = self.run_case(legal=lambda ids: not ids, selected=())
        self.assertEqual(r["status"],"BLOCKED_EVIDENCE")
        self.assertEqual(calls,[])


if __name__ == "__main__":
    unittest.main()
