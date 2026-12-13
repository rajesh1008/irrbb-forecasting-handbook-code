"""Unit tests for Chapter 22 Investigation 4 and Hidden Acceptance Case."""
import unittest
import publish22


class TestPublish22(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = publish22.run()

    def test_investigation4_accepted_submission_then_failed_extract_holds_c1(self):
        inv = self.res["investigation_4_failed_extract"]
        self.assertEqual(inv["final_state"], "EXTRACT_FAILED_HOLD")
        self.assertEqual(inv["live_cube_served"], "C1")
        self.assertEqual(inv["stage_status"], "FAILED_TERMINAL")
        self.assertEqual(inv["verify_status"], "BLOCKED")

    def test_hidden_acceptance_case_stale_executive_holds_c1(self):
        hid = self.res["hidden_acceptance_stale_audience"]
        self.assertEqual(hid["final_state"], "PENDING_STALE_AUDIENCE_HOLD")
        self.assertEqual(hid["live_cube_served"], "C1")
        self.assertEqual(hid["verify_status"], "HOLD_STALE_VIEW")
        self.assertEqual(len(hid["stale_views"]), 1)
        self.assertEqual(hid["stale_views"][0]["audience"], "executive_committee")

    def test_clean_recovery_promotes_c2(self):
        ok = self.res["clean_recovery_publish"]
        self.assertEqual(ok["final_state"], "PUBLISHED_VERIFIED")
        self.assertEqual(ok["live_cube_served"], "C2")


if __name__ == "__main__":
    unittest.main()
