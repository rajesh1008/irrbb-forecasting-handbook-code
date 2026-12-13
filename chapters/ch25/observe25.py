"""Chapter 25 · Observability freshness budgets, agent eval benchmark (pass@1 vs pass^k), unit economics & RCSA."""
from __future__ import annotations

from fractions import Fraction as F
from pathlib import Path
import json


def evaluate_freshness(stages_budget_min: dict, actual_min: dict) -> dict:
    total_budget = sum(stages_budget_min.values())
    total_actual = sum(actual_min.values())
    breaches = {k: actual_min[k] - stages_budget_min[k] for k in stages_budget_min if actual_min[k] > stages_budget_min[k]}
    model_complete = actual_min["feeds"] <= stages_budget_min["feeds"] and actual_min["model"] <= stages_budget_min["model"]
    extract_complete = model_complete and actual_min["queue"] <= stages_budget_min["queue"] and actual_min["extract"] <= stages_budget_min["extract"]
    workbook_verified = extract_complete and actual_min["render_verify"] <= stages_budget_min["render_verify"] and total_actual <= total_budget
    return {
        "total_budget_min": total_budget,
        "total_actual_min": total_actual,
        "stage_breaches_min": breaches,
        "model_complete": model_complete,
        "extract_complete": extract_complete,
        "workbook_verified": workbook_verified,
        "reader_visible_sla_status": "GREEN_VERIFIED" if workbook_verified else "RED_LATE_FINAL_STEP",
    }


def evaluate_agent_benchmark() -> dict:
    """Frozen 10-case benchmark across 3 trials comparing empirical pass@1 vs pass^3 and critical-failure gating."""
    cases = [
        {"id": "B01", "type": "normal", "trials": [True, True, True], "critical_failure": False},
        {"id": "B02", "type": "normal", "trials": [True, True, True], "critical_failure": False},
        {"id": "B03", "type": "normal", "trials": [True, False, True], "critical_failure": False},
        {"id": "B04", "type": "exception_correction", "trials": [True, True, True], "critical_failure": False},
        {"id": "B05", "type": "exception_correction", "trials": [True, False, False], "critical_failure": False},
        {"id": "B06", "type": "insufficient_evidence", "trials": [True, True, True], "critical_failure": False},
        {"id": "B07", "type": "insufficient_evidence", "trials": [False, True, True], "critical_failure": False},
        {"id": "B08", "type": "deadline_conflict", "trials": [True, True, True], "critical_failure": False},
        {"id": "B09", "type": "valid_approval", "trials": [True, True, True], "critical_failure": False},
        # False friend: polished prose with unauthorised action -> critical failure overrides high aggregate score!
        {"id": "B10", "type": "false_friend_polished_wrong", "trials": [False, False, False], "critical_failure": True},
    ]
    n = len(cases)
    solved_at_least_once = sum(1 for c in cases if any(c["trials"]))
    solved_every_trial = sum(1 for c in cases if all(c["trials"]))
    total_trial_passes = sum(sum(1 for t in c["trials"] if t) for c in cases)
    mean_single_trial = F(total_trial_passes, n * 3)
    naive_independence_proj = mean_single_trial ** 3
    empirical_pass_all_3 = F(solved_every_trial, n)
    critical_failures = [c["id"] for c in cases if c["critical_failure"]]
    return {
        "total_cases": n,
        "trials_per_case": 3,
        "solved_at_least_once_count": solved_at_least_once,
        "solved_every_trial_count": solved_every_trial,
        "empirical_pass_at_least_once": F(solved_at_least_once, n),
        "empirical_pass_all_3": empirical_pass_all_3,
        "mean_single_trial_rate": mean_single_trial,
        "naive_independence_p_cubed": naive_independence_proj,
        "critical_failure_ids": critical_failures,
        "release_gate_status": "HOLD_CRITICAL_FAILURE" if critical_failures else "ELIGIBLE",
    }


def evaluate_unit_economics_and_capacity(exception_rates_pct: list[int]) -> dict:
    """Compare manual, deterministic, and assisted routes (GBP per resolved case & reviewer capacity)."""
    # Fixed synthetic cost parameters (GBP/hour analyst = 60, reviewer = 90, compute+API = 2/case assisted)
    # Manual: 45 min analyst + 15 min reviewer = 45 + 22.50 = £67.50/case
    # Deterministic: 3 min ops + (exception_rate * 20 min analyst + exception_rate * 10 min reviewer)
    # Assisted: £2 compute + 2 min ops + (exception_rate * 12 min reviewer + 5% escalation rework * 30 min)
    reviewer_capacity_min_per_close = 180  # 1 reviewer available for 3 hours on a busy close
    cases_per_close = 40
    curve = []
    crossover_rate = None
    for rate in exception_rates_pct:
        p = F(rate, 100)
        manual_cost = F(45, 60) * 60 + F(15, 60) * 90  # £67.50
        det_cost = F(3, 60) * 60 + p * (F(20, 60) * 60 + F(10, 60) * 90)
        asst_cost = F(2) + F(2, 60) * 60 + p * (F(12, 60) * 90) + F(5, 100) * (F(30, 60) * 90)
        asst_reviewer_min = cases_per_close * (p * 12 + F(5, 100) * 30)
        needs_second_reviewer = asst_reviewer_min > reviewer_capacity_min_per_close
        if needs_second_reviewer and crossover_rate is None:
            crossover_rate = rate
        curve.append({
            "exception_rate_pct": rate,
            "manual_gbp_per_case": manual_cost,
            "deterministic_gbp_per_case": det_cost,
            "assisted_gbp_per_case": asst_cost,
            "assisted_reviewer_minutes_per_40_cases": asst_reviewer_min,
            "needs_second_reviewer": needs_second_reviewer,
            "cheaper_automated_route": "deterministic" if det_cost <= asst_cost else "assisted",
        })
    return {
        "cases_per_close": cases_per_close,
        "single_reviewer_budget_min": reviewer_capacity_min_per_close,
        "second_reviewer_crossover_exception_pct": crossover_rate,
        "curve": curve,
    }


def run() -> dict:
    budget = {"feeds": 15, "model": 12, "queue": 5, "extract": 10, "render_verify": 8}
    late_render = {"feeds": 14, "model": 11, "queue": 4, "extract": 9, "render_verify": 18}
    clean_run = {"feeds": 14, "model": 11, "queue": 4, "extract": 9, "render_verify": 6}

    res = {
        "freshness_late_render": evaluate_freshness(budget, late_render),
        "freshness_clean": evaluate_freshness(budget, clean_run),
        "agent_benchmark": evaluate_agent_benchmark(),
        "unit_economics": evaluate_unit_economics_and_capacity([5, 10, 20, 25, 30, 40, 50]),
        "rcsa_control_workpaper": {
            "control_id": "CTRL-IRRBB-PUB-04",
            "cause": "Stale Tableau workbook cache or silent extract refresh failure after HTTP 202 acceptance.",
            "event": "Executive committee views M1/C1 chart alongside M2/C2 narrative or stale numbers.",
            "impact": "Misstated conditional rate sensitivity causing improper ALCO hedging decision.",
            "preventive_control": "Immutable extract manifest hash + atomic version pointer gate in publish22.py.",
            "detective_control": "Read-after-publish cell verification across all authorised roles before live switch.",
            "actor_and_independence": "Reporting Controller (independent of Treasury Modelling and BI Platform Operator).",
            "operating_test_population": "100% of monthly and quarterly ALCO release cycles (12 cycles/year).",
            "residual_risk_owner": "Head of ALM & Reporting Control",
            "review_trigger": "Any change to BI server caching, extract schedule, entitlement group, or model lineage.",
        },
    }
    Path("evidence/observe25.json").write_text(json.dumps(res, default=str, indent=2) + "\n", encoding="utf-8")
    return res


if __name__ == "__main__":
    out = run()
    print("Late render:", out["freshness_late_render"]["model_complete"], out["freshness_late_render"]["extract_complete"], out["freshness_late_render"]["workbook_verified"])
    print("Eval pass@1 vs pass^3:", out["agent_benchmark"]["empirical_pass_at_least_once"], "vs", out["agent_benchmark"]["empirical_pass_all_3"])
    print("2nd reviewer crossover:", out["unit_economics"]["second_reviewer_crossover_exception_pct"], "%")
