"""Unit tests for Chapter 23 row-level entity entitlements."""
import unittest
import access23


class TestAccess23(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = access23.run()

    def test_three_identities_consistent_across_all_surfaces(self):
        ids = self.res["identities"]
        self.assertEqual(ids["uk_analyst"]["dashboard_total_gbp"], 2200000)
        self.assertEqual(ids["eu_analyst"]["dashboard_total_gbp"], -1721250)
        self.assertEqual(ids["group_cro"]["dashboard_total_gbp"], 1172750)
        for u in ("uk_analyst", "eu_analyst", "group_cro"):
            self.assertTrue(ids[u]["surfaces_identical"])
            self.assertEqual(ids[u]["dashboard_total_gbp"], ids[u]["export_total_gbp"])

    def test_broken_export_and_inference_guard(self):
        self.assertTrue(self.res["broken_export_leak_detected"])
        self.assertEqual(self.res["inferred_non_uk_total_if_leaked"], -1027250)


if __name__ == "__main__":
    unittest.main()
