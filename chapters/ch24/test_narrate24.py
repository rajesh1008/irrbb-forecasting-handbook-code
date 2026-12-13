"""Unit tests for Chapter 24 grounded narration, 5-document corpus retrieval, and semantic checker."""
import unittest
import narrate24


class TestNarrate24(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = narrate24.run()

    def test_metadata_filter_excludes_superseded_foreign_and_contradictory(self):
        self.assertEqual(set(self.res["filtered_retrieval_doc_ids"]), {"CUBE-C2-2026Q3", "POL-2026-V2"})
        self.assertEqual(self.res["filtered_retrieval_doc_ids"][0], "POL-2026-V2")
        self.assertIn("NOTE-CONTRADICT-01", self.res["naive_retrieval_doc_ids"])
        self.assertIn("POL-2025-V1", self.res["naive_retrieval_doc_ids"])
        self.assertIn("POL-EU-2026-V2", self.res["naive_retrieval_doc_ids"])

    def test_valid_passes_and_stale_or_injected_blocked(self):
        self.assertEqual(self.res["valid_schema_errors"], [])
        self.assertTrue(self.res["valid_semantic_check"]["passed"])
        self.assertFalse(self.res["stale_c1_blocked"]["passed"])
        self.assertEqual(self.res["injected_schema_errors"], [])
        self.assertFalse(self.res["injected_semantic_blocked"]["passed"])
        self.assertEqual(self.res["abstention_outcome"], "ABSTAIN_INSUFFICIENT_EVIDENCE")


if __name__ == "__main__":
    unittest.main()
