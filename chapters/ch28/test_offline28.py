"""Unit tests for Chapter 28 small treasury offline viewer."""
import unittest
from pathlib import Path
import offline28


class TestOffline28(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = offline28.run()

    def test_offline_reconciles_all_three_views(self):
        self.assertTrue(self.res["reconciled_identical_cells"])
        self.assertTrue(Path("evidence/offline_viewer28.html").exists())
        self.assertEqual(len(self.res["licensed_tableau_only_behaviours"]), 3)


if __name__ == "__main__":
    unittest.main()
