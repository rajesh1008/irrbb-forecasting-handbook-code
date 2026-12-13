"""Unit tests for Chapter 26 look-ahead leakage and nested-forecast research practicum."""
from fractions import Fraction as F
import unittest
import leakage26


class TestLeakage26(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = leakage26.run()

    def test_lookahead_leakage_identified_and_champion_retained(self):
        lk = self.res["leakage_diagnosis"]
        self.assertEqual(lk["first_unavailable_field"], "curve_1y_revised_t1")
        self.assertEqual(lk["champion_mae_bp"], F(5, 2))
        self.assertEqual(lk["challenger_leaked_mae_bp"], F(3, 2))
        self.assertEqual(lk["challenger_clean_mae_bp"], F(4))
        self.assertEqual(lk["winner_on_matched_asof_folds"], "CHAMPION_RETAINED")

    def test_research_practicum_exposes_surrogate_tail_failure(self):
        rp = self.res["research_practicum"]
        self.assertEqual(rp["interior_mean_abs_error_m"], F(0))
        self.assertGreater(rp["tail_mean_abs_error_m"], F(0))
        self.assertGreater(rp["max_tail_error_m"], F(1))


if __name__ == "__main__":
    unittest.main()
