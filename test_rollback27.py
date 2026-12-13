"""Unit tests for Chapter 27 disrupted reporting day and atomic rollback drill."""
import unittest
import rollback27


class TestRollback27(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = rollback27.run()

    def test_failure_preserves_consistent_c1_and_recovery_promotes_c2_atomically(self):
        self.assertTrue(self.res["refresh_failed"])
        self.assertTrue(self.res["partial_commit_blocked"])
        self.assertEqual(self.res["after_failure_live"]["chart_version"], "C1")
        self.assertEqual(self.res["after_failure_live"]["commentary_version"], "C1")
        self.assertTrue(self.res["after_failure_live"]["consistent"])
        self.assertTrue(self.res["recovery_committed"])
        self.assertEqual(self.res["after_recovery_live"]["chart_version"], "C2")
        self.assertEqual(self.res["after_recovery_live"]["commentary_version"], "C2")


if __name__ == "__main__":
    unittest.main()
