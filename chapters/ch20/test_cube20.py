"""Unit tests for Chapter 20 result cube business-key constraints and aggregation rules."""
from fractions import Fraction as F
import unittest
import cube20


class TestCube20(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = cube20.build_cube_db()

    def test_valid_product_rollups(self):
        by_cube = {r["cube_id"]: F(r["total_gbp"]) for r in self.res["rollups"]}
        self.assertEqual(by_cube["C20-MAR-RUN"], F(7325))
        self.assertEqual(by_cube["C20-JUN-RUN"], F(8500))
        self.assertEqual(by_cube["C20-MAR-CON"], F(9125))

    def test_business_key_and_origin_guards(self):
        self.assertTrue(self.res["duplicate_key_rejected"])
        self.assertTrue(self.res["mixed_origin_header_rejected"])
        self.assertTrue(self.res["stock_nonzero_horizon_rejected"])

    def test_ratio_of_sums_beats_average_of_ratios(self):
        self.assertEqual(self.res["ratio_of_sums"], F(46, 120))
        self.assertEqual(self.res["avg_of_ratios"], F(35, 100))
        self.assertNotEqual(self.res["ratio_of_sums"], self.res["avg_of_ratios"])


if __name__ == "__main__":
    unittest.main()
