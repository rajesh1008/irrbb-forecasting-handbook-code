"""Unit and negative tests for Chapter 18 regulatory comparison and crosswalk gate."""
from fractions import Fraction as F
import copy
import json
import unittest
from pathlib import Path
import compare18
import surface17


class TestCompare18(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = json.loads(Path("fixtures/compare18.json").read_text(encoding="utf-8"))
        cls.results = compare18.run()

    def test_ch17_field_end_continuity(self):
        ch17 = surface17.cell(1460000, 186, 75, 1, "internal")
        r = self.results["regimes"]["runoff_internal"]
        self.assertEqual(r["dnii_y1"], F(7325))
        self.assertEqual(r["dev"], F(35849, 4))
        self.assertEqual(r["dnii_y1"], ch17["ire"])
        self.assertEqual(r["dev"], ch17["evs"])
        self.assertEqual(r["seg1_dnii"], F(4625))
        self.assertEqual(r["seg2_surv_dnii"], F(2700))

    def test_replacement_regimes_and_oracle_parity(self):
        cr = self.results["regimes"]["constant_retail"]
        cw = self.results["regimes"]["constant_wholesale_fixed"]
        mp = self.results["regimes"]["management_plan_growth"]
        self.assertEqual(cr["dnii_y1"], F(9125))
        self.assertEqual(cr["dnii_y1"] - F(7325), F(1800))
        self.assertEqual(cw["dnii_y1"], F(125))
        self.assertEqual(cw["dnii_y1"] - F(7325), F(-7200))
        self.assertEqual(mp["dnii_y1"], F(12725))

    def test_gate_matching_inputs(self):
        base = copy.deepcopy(self.fixture["frameworks"]["internal_field_end"])
        res = compare18.evaluate_comparison(base, copy.deepcopy(base), purpose="decision_comparison")
        self.assertEqual(res["disposition"], "ALLOW_COMPARE")
        self.assertEqual(res["blocked_fields"], [])
        self.assertEqual(res["mismatches"], [])
        self.assertFalse(res["legal_reporting_permitted"])

    def test_gate_every_single_field_change(self):
        base = copy.deepcopy(self.fixture["frameworks"]["internal_field_end"])
        for field in compare18.REQUIRED_FIELDS:
            changed = copy.deepcopy(base)
            changed[field] = base[field] + " [MODIFIED]"
            res = compare18.evaluate_comparison(base, changed, purpose="decision_comparison")
            self.assertNotEqual(res["disposition"], "ALLOW_COMPARE", f"Failed to flag {field}")
            self.assertEqual(len(res["mismatches"]), 1)
            self.assertEqual(res["mismatches"][0]["field"], field)
            # Confirm original runs preserved unchanged
            self.assertEqual(res["original_runs_preserved"]["run_a"][field], base[field])
            self.assertEqual(res["original_runs_preserved"]["run_b"][field], changed[field])

    def test_gate_missing_facts(self):
        base = copy.deepcopy(self.fixture["frameworks"]["internal_field_end"])
        missing = copy.deepcopy(base)
        missing["replacement"] = ""
        res = compare18.evaluate_comparison(base, missing, purpose="decision_comparison")
        self.assertEqual(res["disposition"], "HOLD_EVIDENCE_REQUIRED")
        self.assertIn("replacement", res["blocked_fields"])
        self.assertEqual(len(res["missing_fields"]), 1)

    def test_gate_stale_and_consultation_versions(self):
        eff = copy.deepcopy(self.fixture["frameworks"]["basel_srp31_srp98_2026"])
        cons = copy.deepcopy(self.fixture["frameworks"]["basel_p2_consult_2026_11"])
        res_cons = compare18.evaluate_comparison(eff, cons, purpose="regulatory_reporting")
        self.assertEqual(res_cons["disposition"], "HOLD_NON_EFFECTIVE_OR_STALE")
        self.assertFalse(res_cons["legal_reporting_permitted"])

        stale = copy.deepcopy(eff)
        stale["status"] = "STALE_SUPERSEDED"
        res_stale = compare18.evaluate_comparison(eff, stale, purpose="decision_comparison")
        self.assertEqual(res_stale["disposition"], "HOLD_NON_EFFECTIVE_OR_STALE")

    def test_gate_conflicting_instructions(self):
        a = copy.deepcopy(self.fixture["frameworks"]["internal_field_end"])
        b = copy.deepcopy(a)
        b["instruction_conflict"] = True
        res = compare18.evaluate_comparison(a, b, purpose="decision_comparison")
        self.assertEqual(res["disposition"], "HOLD_CONFLICTING_INSTRUCTIONS")
        self.assertIsNotNone(res["conflict_error"])

    def test_gate_plausible_wrong_answer_headline_trap(self):
        a = copy.deepcopy(self.fixture["frameworks"]["internal_field_end"])
        b = copy.deepcopy(a)
        b["replacement"] = "Constant balance with offsetting wholesale hedge"
        a["headline_value"] = 7325
        b["headline_value"] = 7325
        res = compare18.evaluate_comparison(a, b, purpose="decision_comparison")
        self.assertEqual(res["disposition"], "BLOCK_INCOMPATIBLE_BASIS")
        self.assertTrue(res["headline_equality_trap"])

    def test_gate_controlled_harmonised_rerun_vs_legal_reporting(self):
        a = copy.deepcopy(self.fixture["frameworks"]["internal_field_end"])
        b = copy.deepcopy(a)
        b["vintage"] = "F17.1-harmonised-rerun"
        res = compare18.evaluate_comparison(a, b, purpose="harmonised_experiment", controlled_rerun=True)
        self.assertEqual(res["disposition"], "ALLOW_HARMONISED_EXPERIMENT_ONLY")
        self.assertFalse(res["legal_reporting_permitted"])

    def test_eba_five_year_nmd_cap(self):
        eu_ok = self.results["eba_nmd_cap"]["eu_sub_eur_compliant"]
        uk_br = self.results["eba_nmd_cap"]["uk_parent_gbp_breach"]
        self.assertEqual(eu_ok["aggregate_weighted_average_years"], F(46, 10))
        self.assertEqual(eu_ok["individual_clipped_average_years"], F(34, 10))
        self.assertTrue(eu_ok["within_eba_aggregate_cap"])
        self.assertEqual(uk_br["aggregate_weighted_average_years"], F(52, 10))
        self.assertFalse(uk_br["within_eba_aggregate_cap"])

    def test_inr_repricing_vs_maturity_distinction(self):
        inr = self.results["inr_repricing"]
        self.assertEqual(inr["total_assets"], F(1000))
        self.assertEqual(inr["total_liabilities"], F(920))
        self.assertEqual(inr["equity_residual"], F(80))
        self.assertEqual(inr["tga_1y_cumulative_gap"], F(320))
        self.assertGreater(inr["ear_1y_repricing_basis"], F(0))
        self.assertLess(inr["ear_1y_wrong_maturity_only_basis"], F(0))
        self.assertNotEqual(inr["ear_1y_repricing_basis"], inr["ear_1y_wrong_maturity_only_basis"])

    def test_cross_border_group_reconciliation(self):
        grp = self.results["cross_border_group"]
        self.assertEqual(grp["naive_unharmonised_sum_gbp"], F(-330000))
        self.assertEqual(grp["harmonised_basel_dnii_gbp"], F(1578750))
        self.assertFalse(grp["eu_standalone_nii_sot_breach_5pct"])
        self.assertFalse(grp["eu_standalone_eve_sot_breach_15pct"])

    def test_assessments_reg_a_and_reg_b(self):
        a = self.results["assessments"]["reg_a"]
        b = self.results["assessments"]["reg_b"]
        self.assertNotEqual(a["runoff"]["dnii_y1"], b["runoff"]["dnii_y1"])
        self.assertGreater(a["diff_const_minus_runoff"], F(0))
        self.assertLess(a["diff_alt_minus_runoff"], F(0))
        self.assertGreater(b["diff_const_minus_runoff"], F(0))
        self.assertLess(b["diff_alt_minus_runoff"], F(0))


if __name__ == "__main__":
    unittest.main()
