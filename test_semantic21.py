"""Unit tests for Chapter 21 Tableau semantic design and order of operations."""
from fractions import Fraction as F
import unittest
import semantic21


class TestSemantic21(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = semantic21.compute_semantic_checks()

    def test_ratio_of_sums_vs_avg_of_ratios(self):
        self.assertEqual(self.res["ratio_of_sums_pct"], F(33, 10))
        self.assertEqual(self.res["avg_of_ratios_pct"], F(19, 6))
        self.assertEqual(self.res["ratio_distortion_bp"], F(40, 3))

    def test_fixed_filter_order_and_sql_rebuild(self):
        self.assertEqual(self.res["wrong_fixed_before_dim_nim_pct"], F(23, 10))
        self.assertEqual(self.res["correct_context_filter_nim_pct"], F(23, 6))
        self.assertEqual(self.res["sql_reconciled_nim_pct"], self.res["correct_context_filter_nim_pct"])


if __name__ == "__main__":
    unittest.main()
