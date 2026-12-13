"""Unit tests for Chapter 25 observability, agent evals, and unit economics."""
from fractions import Fraction as F
import unittest
import observe25


class TestObserve25(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = observe25.run()

    def test_late_render_keeps_model_and_extract_distinct_from_workbook(self):
        late = self.res["freshness_late_render"]
        self.assertTrue(late["model_complete"])
        self.assertTrue(late["extract_complete"])
        self.assertFalse(late["workbook_verified"])
        self.assertEqual(late["reader_visible_sla_status"], "RED_LATE_FINAL_STEP")
        self.assertTrue(self.res["freshness_clean"]["workbook_verified"])

    def test_benchmark_pass_at_1_vs_pass_all_3_and_critical_gate(self):
        b = self.res["agent_benchmark"]
        self.assertEqual(b["empirical_pass_at_least_once"], F(9, 10))
        self.assertEqual(b["empirical_pass_all_3"], F(6, 10))
        self.assertEqual(b["critical_failure_ids"], ["B10"])
        self.assertEqual(b["release_gate_status"], "HOLD_CRITICAL_FAILURE")

    def test_reviewer_capacity_crossover(self):
        u = self.res["unit_economics"]
        self.assertEqual(u["second_reviewer_crossover_exception_pct"], 30)


if __name__ == "__main__":
    unittest.main()
