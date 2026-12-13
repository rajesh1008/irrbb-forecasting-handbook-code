"""Unit tests for Chapter 29 committee challenge."""
from fractions import Fraction as F
import unittest
import challenge29


class TestChallenge29(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = challenge29.run()

    def test_constant_base_with_moving_ire_and_eve(self):
        self.assertTrue(self.res["base_nii_identical"])
        self.assertEqual(self.res["ire_shift_m"], F(-2, 10))
        self.assertEqual(self.res["deve_shift_m"], F(-17, 20))


if __name__ == "__main__":
    unittest.main()
