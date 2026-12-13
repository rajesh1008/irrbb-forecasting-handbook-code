"""Unit tests for Chapter 19 model refresh, Investigation 5, and exact champion rollback."""
from fractions import Fraction as F
import json
import unittest
from pathlib import Path
import refresh19


class TestRefresh19(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = refresh19.run()
        cls.turn_proto = json.loads(Path("evidence/turn.json").read_text(encoding="utf-8"))

    def test_investigation5_matches_turn_prototype(self):
        m1 = self.results["scores"]["M1_champion"]
        m2 = self.results["scores"]["M2_turn_fail_drift"]
        self.assertEqual(m1["overall_mae_bp"], F(32, 10))
        self.assertEqual(m1["turn_mae_bp"], F(4))
        self.assertEqual(m2["overall_mae_bp"], F(26, 10))
        self.assertEqual(m2["turn_mae_bp"], F(9))
        self.assertAlmostEqual(float(m2["overall_mae_bp"]), self.turn_proto["A"]["mae"])
        self.assertAlmostEqual(float(m1["overall_mae_bp"]), self.turn_proto["B"]["mae"])
        self.assertTrue(m2["beats_champion_mean"])
        self.assertFalse(m2["passes_turn_gate"])
        self.assertFalse(m2["eligible_for_staging"])

    def test_unexplained_drift_escalates_despite_better_accuracy_and_turn(self):
        m2b = self.results["scores"]["M2b_good_accuracy_unexplained_drift"]
        self.assertTrue(m2b["beats_champion_mean"])
        self.assertTrue(m2b["passes_turn_gate"])
        self.assertFalse(m2b["passes_drift_gate"])
        self.assertEqual(m2b["dnii_drift_gbp"], F(-96000))
        self.assertEqual(self.results["unexplained_drift_escalation_despite_accuracy"]["validation_status"], "ESCALATED_UNEXPLAINED_DRIFT")
        self.assertEqual(self.results["unexplained_drift_escalation_despite_accuracy"]["staging_status"], "BLOCKED_UNVALIDATED")

    def test_exact_champion_recreation_after_failed_staging(self):
        inv = self.results["investigation_5_turn_fail_rollback"]
        self.assertTrue(inv["restored_champion_matches_original_digest"])
        self.assertEqual(inv["restored_dnii_gbp"], 600000)
        statuses = [row["status"] for row in inv["trace"]]
        self.assertIn("BLOCKED_FAILED_VALIDATION", statuses)
        self.assertIn("ROLLED_BACK_VERIFIED", statuses)

    def test_controlled_promotion_and_segregation_of_duties(self):
        ok = self.results["controlled_promotion_trace"]
        self.assertEqual(ok["self_validation_blocked"], "REJECTED_INDEPENDENCE")
        self.assertEqual(ok["final_status"], "PROMOTED")
        self.assertEqual(ok["active_model"], "M3")


if __name__ == "__main__":
    unittest.main()
