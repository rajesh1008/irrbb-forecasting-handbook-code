"""Unit tests for Chapter 30 capstone forecast release dossier and defence recomputation."""
from fractions import Fraction as F
import unittest
import capstone30


class TestCapstone30(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = capstone30.run()

    def test_v1_matches_opening_and_advanced_oracles(self):
        c1 = {c["cell_id"]: c["value_gbp"] for c in self.res["staged_v1_revoked_on_late_curve"]["cells"]}
        self.assertEqual(c1["CELL-1"], F(3400000))
        self.assertEqual(c1["CELL-2"], F(4000000))
        self.assertEqual(c1["CELL-3"], F(600000))
        self.assertEqual(c1["CELL-4"], F(-150000))

    def test_late_curve_v2_atomic_and_defence_invariance(self):
        v2 = self.res["released_v2_atomic_consistent"]
        self.assertTrue(v2["versions_match"])
        self.assertEqual(v2["chart_hash"], v2["commentary_hash"])
        c2 = {c["cell_id"]: c["value_gbp"] for c in v2["cells"]}
        cd = {c["cell_id"]: c["value_gbp"] for c in self.res["examiner_defence_beta_65"]["cells"]}
        self.assertEqual(c2["CELL-1"], cd["CELL-1"])  # Base NII invariant!
        self.assertEqual(c2["CELL-3"], F(750000))
        self.assertEqual(cd["CELL-3"], F(600000))


if __name__ == "__main__":
    unittest.main()
