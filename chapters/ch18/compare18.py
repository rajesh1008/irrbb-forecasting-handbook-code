"""Chapter 18 · Regulatory comparison, crosswalk engine and multi-jurisdiction checks.

Synthetic teaching module using exact rational arithmetic (fractions.Fraction).
No live market feeds, no statutory filing assertion, no external network calls.
"""
from __future__ import annotations

from fractions import Fraction as F
from pathlib import Path
import csv
import json
import surface17

FIXTURE_PATH = Path("fixtures/compare18.json")

REQUIRED_FIELDS = (
    "legal_entity",
    "jurisdiction",
    "population",
    "currency",
    "vintage",
    "measurement_date",
    "earnings_horizon",
    "shock_paths",
    "behavioural_assumptions",
    "margins",
    "replacement",
    "discounting",
    "sign",
    "units",
    "authority",
    "effective_version",
)

EVIDENCE_REQUIREMENTS = {
    "legal_entity": "Signed entity perimeter certificate confirming identical legal entity or explicit consolidation rules.",
    "jurisdiction": "Legal/regulatory scope opinion establishing which statutory regime governs each entity.",
    "population": "Reconciled product population manifest proving identical included and excluded balances.",
    "currency": "Currency-specific reporting confirmation or Board-approved FX translation instruction.",
    "vintage": "Immutable run vintage receipt matching approved methodology and calibration edition.",
    "measurement_date": "Matched valuation/as-of date confirmation with identical close cutoff.",
    "earnings_horizon": "Explicit horizon mapping confirming identical accrual start and end dates.",
    "shock_paths": "Approved scenario specification aligning shock magnitudes, curve shapes and floor rules.",
    "behavioural_assumptions": "Validated behavioural parameter card (NMD repricing, prepayment and redemption rules).",
    "margins": "Margin treatment memo confirming consistent inclusion or exclusion of commercial spreads.",
    "replacement": "Balance-sheet policy mandate specifying run-off, constant-balance or management-plan rules.",
    "discounting": "Discount curve specification confirming consistent risk-free vs spread-adjusted discounting.",
    "sign": "Signed metric sign convention register distinguishing bank gain/loss from customer perspective.",
    "units": "Unit conversion and rounding specification (exact currency units vs % of Tier 1 capital).",
    "authority": "Named governance owner confirming internal decision vs statutory supervisory submission.",
    "effective_version": "Primary legal/standards status verification separating effective law from consultations.",
}

CRITICAL_BLOCK_FIELDS = {
    "legal_entity",
    "jurisdiction",
    "population",
    "currency",
    "measurement_date",
    "earnings_horizon",
    "shock_paths",
    "replacement",
    "discounting",
    "sign",
    "units",
    "effective_version",
}


def compute_regime(
    opening: int,
    repayment: int,
    payment_day: int,
    savings_offer_bp: int,
    rep_amount: int,
    rep_asset_base: int,
    rep_asset_shock: int,
    rep_fund_base: int,
    rep_fund_shock: int,
    growth_amount: int = 0,
    growth_asset_base: int = 0,
    growth_asset_shock: int = 0,
    growth_fund_base: int = 0,
    growth_fund_shock: int = 0,
    year_days: int = 365,
    df_base_y1: F = F(96, 100),
    df_base_y2: F = F(92, 100),
    df_shock_y1: F = F(95, 100),
    df_shock_y2: F = F(90, 100),
) -> dict:
    """Compute exact Year-1, Year-2 and 2-year PV metrics from raw dated legs.

    Preserves the first (payment_day - 1) days on the opening book and the
    remaining (year_days - payment_day + 1) days on the post-repayment book
    plus any explicit replacement and growth legs dated from payment_day.
    """
    if not (1 <= payment_day <= year_days + 1):
        raise ValueError("payment_day out of bounds")
    if repayment < 0 or repayment > opening:
        raise ValueError("repayment out of bounds")
    if rep_amount < 0 or growth_amount < 0:
        raise ValueError("negative replacement or growth")

    before_days = payment_day - 1
    after_days = year_days - before_days
    surviving = opening - repayment
    denom = year_days * 10000

    # Surviving opening book (identical to Field End internal run-off leg)
    y1_loan_base = F(600 * (opening * before_days + surviving * after_days), denom)
    y1_loan_shock = F(700 * (opening * before_days + surviving * after_days), denom)
    y1_sav_base = F(200 * (opening * before_days + surviving * after_days), denom)
    y1_sav_shock = F((200 + savings_offer_bp) * (opening * before_days + surviving * after_days), denom)

    # Replacement leg active from payment_day through day 365 (after_days)
    y1_rep_asset_base = F(rep_asset_base * rep_amount * after_days, denom)
    y1_rep_asset_shock = F(rep_asset_shock * rep_amount * after_days, denom)
    y1_rep_fund_base = F(rep_fund_base * rep_amount * after_days, denom)
    y1_rep_fund_shock = F(rep_fund_shock * rep_amount * after_days, denom)

    # Dynamic growth leg active from payment_day through day 365 (after_days)
    y1_gr_asset_base = F(growth_asset_base * growth_amount * after_days, denom)
    y1_gr_asset_shock = F(growth_asset_shock * growth_amount * after_days, denom)
    y1_gr_fund_base = F(growth_fund_base * growth_amount * after_days, denom)
    y1_gr_fund_shock = F(growth_fund_shock * growth_amount * after_days, denom)

    base_y1 = (y1_loan_base - y1_sav_base) + (y1_rep_asset_base - y1_rep_fund_base) + (y1_gr_asset_base - y1_gr_fund_base)
    shock_y1 = (y1_loan_shock - y1_sav_shock) + (y1_rep_asset_shock - y1_rep_fund_shock) + (y1_gr_asset_shock - y1_gr_fund_shock)
    dnii_y1 = shock_y1 - base_y1

    # Year 2 full year on surviving + replacement + growth balances
    y2_surv_base = F((600 - 200) * surviving, 10000)
    y2_surv_shock = F((700 - (200 + savings_offer_bp)) * surviving, 10000)
    y2_rep_base = F((rep_asset_base - rep_fund_base) * rep_amount, 10000)
    y2_rep_shock = F((rep_asset_shock - rep_fund_shock) * rep_amount, 10000)
    y2_gr_base = F((growth_asset_base - growth_fund_base) * growth_amount, 10000)
    y2_gr_shock = F((growth_asset_shock - growth_fund_shock) * growth_amount, 10000)

    base_y2 = y2_surv_base + y2_rep_base + y2_gr_base
    shock_y2 = y2_surv_shock + y2_rep_shock + y2_gr_shock
    dnii_y2 = shock_y2 - base_y2

    pv_base = df_base_y1 * base_y1 + df_base_y2 * base_y2
    pv_shock = df_shock_y1 * shock_y1 + df_shock_y2 * shock_y2
    dev = pv_shock - pv_base

    # Segment breakdown for hand trace
    seg1_dnii = F((100 - savings_offer_bp) * opening * before_days, denom)
    seg2_surv_dnii = F((100 - savings_offer_bp) * surviving * after_days, denom)
    seg2_rep_dnii = (y1_rep_asset_shock - y1_rep_fund_shock) - (y1_rep_asset_base - y1_rep_fund_base)
    seg2_gr_dnii = (y1_gr_asset_shock - y1_gr_fund_shock) - (y1_gr_asset_base - y1_gr_fund_base)

    assert seg1_dnii + seg2_surv_dnii + seg2_rep_dnii + seg2_gr_dnii == dnii_y1

    return {
        "before_days": before_days,
        "after_days": after_days,
        "surviving_balance": surviving,
        "replacement_amount": rep_amount,
        "growth_amount": growth_amount,
        "closing_assets": surviving + rep_amount + growth_amount,
        "base_y1": base_y1,
        "shock_y1": shock_y1,
        "dnii_y1": dnii_y1,
        "seg1_dnii": seg1_dnii,
        "seg2_surv_dnii": seg2_surv_dnii,
        "seg2_rep_dnii": seg2_rep_dnii,
        "seg2_gr_dnii": seg2_gr_dnii,
        "base_y2": base_y2,
        "shock_y2": shock_y2,
        "dnii_y2": dnii_y2,
        "pv_base": pv_base,
        "pv_shock": pv_shock,
        "dev": dev,
    }


def independent_regime_oracle(
    opening: int,
    repayment: int,
    payment_day: int,
    savings_offer_bp: int,
    rep_amount: int,
    rep_asset_base: int,
    rep_asset_shock: int,
    rep_fund_base: int,
    rep_fund_shock: int,
    growth_amount: int = 0,
    growth_asset_base: int = 0,
    growth_asset_shock: int = 0,
    growth_fund_base: int = 0,
    growth_fund_shock: int = 0,
) -> dict:
    """Independent day-by-day loop oracle (no shared code with compute_regime)."""
    base_y1 = F(0)
    shock_y1 = F(0)
    for day in range(1, 366):
        if day < payment_day:
            bal = opening
            base_y1 += F(bal * (600 - 200), 3650000)
            shock_y1 += F(bal * (700 - (200 + savings_offer_bp)), 3650000)
        else:
            bal = opening - repayment
            base_y1 += F(bal * (600 - 200), 3650000)
            shock_y1 += F(bal * (700 - (200 + savings_offer_bp)), 3650000)
            if rep_amount:
                base_y1 += F(rep_amount * (rep_asset_base - rep_fund_base), 3650000)
                shock_y1 += F(rep_amount * (rep_asset_shock - rep_fund_shock), 3650000)
            if growth_amount:
                base_y1 += F(growth_amount * (growth_asset_base - growth_fund_base), 3650000)
                shock_y1 += F(growth_amount * (growth_asset_shock - growth_fund_shock), 3650000)
    surv = opening - repayment
    base_y2 = (
        F(surv * 400, 10000)
        + F(rep_amount * (rep_asset_base - rep_fund_base), 10000)
        + F(growth_amount * (growth_asset_base - growth_fund_base), 10000)
    )
    shock_y2 = (
        F(surv * (500 - savings_offer_bp), 10000)
        + F(rep_amount * (rep_asset_shock - rep_fund_shock), 10000)
        + F(growth_amount * (growth_asset_shock - growth_fund_shock), 10000)
    )
    pv_base = F(96, 100) * base_y1 + F(92, 100) * base_y2
    pv_shock = F(95, 100) * shock_y1 + F(90, 100) * shock_y2
    return {
        "base_y1": base_y1,
        "shock_y1": shock_y1,
        "dnii_y1": shock_y1 - base_y1,
        "base_y2": base_y2,
        "shock_y2": shock_y2,
        "dnii_y2": shock_y2 - base_y2,
        "pv_base": pv_base,
        "pv_shock": pv_shock,
        "dev": pv_shock - pv_base,
    }


def evaluate_comparison(
    run_a: dict,
    run_b: dict,
    *,
    purpose: str = "decision_comparison",
    controlled_rerun: bool = False,
) -> dict:
    """Executable comparison gate across all 16 crosswalk fields.

    Preserves both original run records unchanged. Identifies every missing,
    stale, non-effective, conflicting or mismatched field, states the exact
    evidence needed to clear it, and separates a common-basis harmonised
    experiment from a legal/regulatory reporting assertion.
    """
    if purpose not in ("decision_comparison", "harmonised_experiment", "regulatory_reporting"):
        raise ValueError("invalid purpose")

    preserved_a = json.loads(json.dumps(run_a))
    preserved_b = json.loads(json.dumps(run_b))

    blocked = []
    warnings = []
    missing_fields = []
    stale_or_non_effective = []

    for label, run in (("run_a", run_a), ("run_b", run_b)):
        status = run.get("status", "")
        if status == "CONSULTATION_NOT_EFFECTIVE":
            stale_or_non_effective.append({
                "run": label,
                "field": "effective_version",
                "reason": "Consultative draft is not an effective legal or supervisory requirement.",
                "evidence_required": EVIDENCE_REQUIREMENTS["effective_version"],
            })
        elif status == "STALE_SUPERSEDED":
            stale_or_non_effective.append({
                "run": label,
                "field": "vintage",
                "reason": "Superseded methodology or calibration vintage cannot be compared as current.",
                "evidence_required": EVIDENCE_REQUIREMENTS["vintage"],
            })
        elif status == "COMMENCEMENT_PENDING":
            if purpose == "regulatory_reporting":
                stale_or_non_effective.append({
                    "run": label,
                    "field": "effective_version",
                    "reason": "Commencement date has not been formally notified; cannot assert binding statutory compliance.",
                    "evidence_required": "Official commencement notification from competent authority.",
                })

    for field in REQUIRED_FIELDS:
        va = run_a.get(field)
        vb = run_b.get(field)
        if va is None or str(va).strip() == "" or vb is None or str(vb).strip() == "":
            missing_fields.append({
                "field": field,
                "run_a": va,
                "run_b": vb,
                "reason": f"Missing required fact for '{field}' in one or both runs.",
                "evidence_required": EVIDENCE_REQUIREMENTS[field],
            })
            blocked.append(field)
            continue

        if va != vb:
            entry = {
                "field": field,
                "run_a": va,
                "run_b": vb,
                "severity": "BLOCK" if field in CRITICAL_BLOCK_FIELDS else "HOLD",
                "reason": f"Mismatch on '{field}': '{va}' vs '{vb}'.",
                "evidence_required": EVIDENCE_REQUIREMENTS[field],
            }
            if field in CRITICAL_BLOCK_FIELDS:
                blocked.append(field)
            warnings.append(entry)

    # Check for conflicting instruction flag
    conflict_error = None
    if run_a.get("instruction_conflict") or run_b.get("instruction_conflict"):
        conflict_error = "Conflicting governance instructions detected; resolve authority before comparing."
        if "authority" not in blocked:
            blocked.append("authority")

    # Plausible wrong answer check: identical headline number masking policy/sign/horizon mismatch
    headline_trap = False
    if (
        run_a.get("headline_value") is not None
        and run_b.get("headline_value") is not None
        and run_a.get("headline_value") == run_b.get("headline_value")
        and (blocked or warnings)
    ):
        headline_trap = True

    # Determine disposition
    if stale_or_non_effective:
        disposition = "HOLD_NON_EFFECTIVE_OR_STALE"
        legal_reporting_permitted = False
    elif missing_fields:
        disposition = "HOLD_EVIDENCE_REQUIRED"
        legal_reporting_permitted = False
    elif conflict_error:
        disposition = "HOLD_CONFLICTING_INSTRUCTIONS"
        legal_reporting_permitted = False
    elif blocked:
        disposition = "BLOCK_INCOMPATIBLE_BASIS"
        legal_reporting_permitted = False
    elif warnings:
        if controlled_rerun and purpose == "harmonised_experiment":
            disposition = "ALLOW_HARMONISED_EXPERIMENT_ONLY"
            legal_reporting_permitted = False
        else:
            disposition = "HOLD_EVIDENCE_REQUIRED"
            legal_reporting_permitted = False
    else:
        if purpose == "regulatory_reporting":
            # Regulatory reporting requires explicit binding authority and effective status
            if (
                run_a.get("status") in ("EFFECTIVE_BINDING_EU_REGULATION", "EFFECTIVE_LOCAL_DIRECTIONS")
                and run_b.get("status") in ("EFFECTIVE_BINDING_EU_REGULATION", "EFFECTIVE_LOCAL_DIRECTIONS")
            ):
                disposition = "ALLOW_REGULATORY_COMPARISON"
                legal_reporting_permitted = True
            else:
                disposition = "ALLOW_HARMONISED_EXPERIMENT_ONLY"
                legal_reporting_permitted = False
        elif controlled_rerun:
            disposition = "ALLOW_HARMONISED_EXPERIMENT_ONLY" if purpose == "harmonised_experiment" else "ALLOW_CONTROLLED_COMPARISON"
            legal_reporting_permitted = False
        else:
            disposition = "ALLOW_COMPARE"
            legal_reporting_permitted = False

    return {
        "purpose": purpose,
        "controlled_rerun": controlled_rerun,
        "disposition": disposition,
        "legal_reporting_permitted": legal_reporting_permitted,
        "headline_equality_trap": headline_trap,
        "blocked_fields": sorted(set(blocked)),
        "missing_fields": missing_fields,
        "stale_or_non_effective": stale_or_non_effective,
        "mismatches": warnings,
        "conflict_error": conflict_error,
        "original_runs_preserved": {
            "run_a": preserved_a,
            "run_b": preserved_b,
        },
    }


def evaluate_eba_nmd_cap(case: dict) -> dict:
    """Compare EBA/GL/2022/14 aggregate 5-year NMD cap vs individual product clipping."""
    cap = F(case["cap_years"])
    total_bal = sum(b["balance"] for b in case["buckets"])
    weighted_num = sum(b["balance"] * b["repricing_years"] for b in case["buckets"])
    aggregate_avg = F(weighted_num, total_bal)

    clipped_num = sum(b["balance"] * min(b["repricing_years"], case["cap_years"]) for b in case["buckets"])
    clipped_avg = F(clipped_num, total_bal)

    compliant = aggregate_avg <= cap
    return {
        "currency": case["currency"],
        "total_balance": total_bal,
        "cap_years": cap,
        "aggregate_weighted_average_years": aggregate_avg,
        "individual_clipped_average_years": clipped_avg,
        "distortion_years": aggregate_avg - clipped_avg,
        "within_eba_aggregate_cap": compliant,
        "supervisory_action": (
            "COMPLIANT_NO_CLIPPING_REQUIRED"
            if compliant
            else "EXCEEDS_5Y_CAP_REQUIRES_RECALIBRATION_OR_EBA_DEVIATION_JUSTIFICATION_AND_PILLAR3_DISCLOSURE"
        ),
    }


def evaluate_inr_repricing(inr_book: dict) -> dict:
    """Compute RBI ALM TGA (by earlier of maturity or repricing) vs DGA (duration) and management plan."""
    shock = F(inr_book["shock_bp"], 10000)
    buckets_order = ("1d_28d", "29d_3m", "3m_6m", "6m_1y", "1y_3y", "3y_5y")
    tga = {b: {"rsa": F(0), "rsl": F(0), "gap": F(0)} for b in buckets_order}

    total_assets = F(0)
    total_liabs = F(0)
    weighted_dur_a = F(0)
    weighted_dur_l = F(0)
    ear_1y = F(0)
    maturity_only_ear_1y = F(0)

    for pos in inr_book["positions"]:
        p = F(pos["principal"])
        dur = F(pos["mod_duration"])
        rep_days = pos["repricing_days"]
        mat_days = pos["maturity_days"]
        bkt = pos["tga_bucket"]
        # Earlier of maturity or repricing governs TGA repricing date
        effective_rep = min(rep_days, mat_days)
        frac_1y_rep = max(F(0), F(365 - effective_rep, 365))
        frac_1y_mat = max(F(0), F(365 - mat_days, 365))

        if pos["side"] == "asset":
            tga[bkt]["rsa"] += p
            total_assets += p
            weighted_dur_a += p * dur
            ear_1y += p * shock * frac_1y_rep
            maturity_only_ear_1y += p * shock * frac_1y_mat
        else:
            tga[bkt]["rsl"] += p
            total_liabs += p
            weighted_dur_l += p * dur
            ear_1y -= p * shock * frac_1y_rep
            maturity_only_ear_1y -= p * shock * frac_1y_mat

    cum_gap = F(0)
    tga_rows = []
    for b in buckets_order:
        gap = tga[b]["rsa"] - tga[b]["rsl"]
        cum_gap += gap
        tga[b]["gap"] = gap
        tga_rows.append({
            "bucket": b,
            "rsa": tga[b]["rsa"],
            "rsl": tga[b]["rsl"],
            "gap": gap,
            "cumulative_gap": cum_gap,
        })

    da = weighted_dur_a / total_assets
    dl = weighted_dur_l / total_liabs
    leverage = total_liabs / total_assets
    duration_gap = da - leverage * dl
    delta_mve = -duration_gap * total_assets * shock
    delta_mve_pct_capital = (delta_mve / F(inr_book["capital_funds"])) * 100

    # Separate management-plan incremental NII (not part of static TGA return)
    plan_net_spread_base = F(inr_book["plan_growth_lending"] * inr_book["plan_growth_coupon_bp"] - inr_book["plan_growth_deposit"] * inr_book["plan_growth_deposit_bp"], 10000)

    return {
        "currency": inr_book["currency"],
        "shock_bp": inr_book["shock_bp"],
        "total_assets": total_assets,
        "total_liabilities": total_liabs,
        "equity_residual": total_assets - total_liabs,
        "tga_rows": tga_rows,
        "tga_1y_cumulative_gap": sum(r["gap"] for r in tga_rows[:4]),
        "ear_1y_repricing_basis": ear_1y,
        "ear_1y_wrong_maturity_only_basis": maturity_only_ear_1y,
        "ear_misclassification_error": ear_1y - maturity_only_ear_1y,
        "asset_mod_duration": da,
        "liability_mod_duration": dl,
        "leverage_ratio": leverage,
        "duration_gap": duration_gap,
        "delta_mve": delta_mve,
        "delta_mve_pct_capital_funds": delta_mve_pct_capital,
        "management_plan_incremental_nii": plan_net_spread_base,
        "statutory_vs_plan_rule": "Do not blend management_plan_incremental_nii into static RBI ALM TGA/DGA returns.",
    }


def evaluate_cross_border_group(group: dict) -> dict:
    """Reconcile UK parent and EU subsidiary under harmonised vs unharmonised shocks."""
    fx = F(group["fx_gbp_per_eur"])
    uk = group["uk_parent"]
    eu = group["eu_subsidiary"]

    # Naive invalid sum: UK internal +100 bp GBP + EU 200 bp EUR translated at 0.85
    naive_unharmonised_gbp = F(uk["internal_100bp_dnii"]) + F(eu["eu_200bp_dnii"]) * fx

    # Harmonised Basel July 2024 recalibrated parallel shocks (GBP +275 bp, EUR +225 bp)
    harmonised_basel_dnii_gbp = F(uk["basel_275bp_dnii"]) + F(eu["basel_225bp_dnii"]) * fx
    harmonised_basel_deve_gbp = F(uk["basel_275bp_deve"]) + F(eu["basel_225bp_deve"]) * fx

    # EU subsidiary SOT checks under EU 2024/856 (standalone EU entity only!)
    eu_nii_sot_pct = F(eu["eu_200bp_dnii"], eu["tier1_capital"]) * 100
    eu_eve_sot_pct = F(eu["eu_200bp_deve"], eu["tier1_capital"]) * 100

    group_tier1_gbp = F(uk["tier1_capital"]) + F(eu["tier1_capital"]) * fx
    group_basel_eve_pct = (harmonised_basel_deve_gbp / group_tier1_gbp) * 100

    return {
        "fx_gbp_per_eur": fx,
        "naive_unharmonised_sum_gbp": naive_unharmonised_gbp,
        "harmonised_basel_dnii_gbp": harmonised_basel_dnii_gbp,
        "harmonised_basel_deve_gbp": harmonised_basel_deve_gbp,
        "unharmonised_distortion_gbp": harmonised_basel_dnii_gbp - naive_unharmonised_gbp,
        "eu_standalone_nii_sot_pct_t1": eu_nii_sot_pct,
        "eu_standalone_nii_sot_breach_5pct": abs(eu_nii_sot_pct) > 5 and eu_nii_sot_pct < 0,
        "eu_standalone_eve_sot_pct_t1": eu_eve_sot_pct,
        "eu_standalone_eve_sot_breach_15pct": abs(eu_eve_sot_pct) > 15 and eu_eve_sot_pct < 0,
        "group_tier1_gbp": group_tier1_gbp,
        "group_basel_eve_pct_t1": group_basel_eve_pct,
    }


def write_outputs(results: dict, d: dict) -> None:
    Path("evidence/compare18.json").write_text(
        json.dumps(results, default=str, indent=2) + "\n", encoding="utf-8"
    )

    # Machine-readable crosswalk JSON and CSV
    Path("evidence/crosswalk18.json").write_text(
        json.dumps(d["frameworks"], indent=2) + "\n", encoding="utf-8"
    )
    fw_keys = list(d["frameworks"].keys())
    with open("evidence/crosswalk18.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["field", *fw_keys])
        w.writerow(["status", *[d["frameworks"][k]["status"] for k in fw_keys]])
        for field in REQUIRED_FIELDS:
            w.writerow([field, *[d["frameworks"][k][field] for k in fw_keys]])

    # INR repricing CSV
    with open("evidence/inr_repricing18.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["bucket", "rsa_inr_m", "rsl_inr_m", "gap_inr_m", "cumulative_gap_inr_m"])
        for row in results["inr_repricing"]["tga_rows"]:
            w.writerow([row["bucket"], str(row["rsa"]), str(row["rsl"]), str(row["gap"]), str(row["cumulative_gap"])])

    # Standalone local comparison HTML
    lines = [
        "<!doctype html><html lang='en-GB'><meta charset='utf-8'><title>Chapter 18 · Regulatory Comparison</title>",
        "<style>body{font:16px/1.5 system-ui;margin:auto;padding:1em;max-width:60rem;color:#123354}table{border-collapse:collapse;width:100%;margin:1em 0}th,td{border:1px solid #ccd;padding:.4em .6em;text-align:right}th:first-child,td:first-child{text-align:left}th{background:#022E8D;color:#fff}</style>",
        "<h1>Chapter 18 · Two Results with the Same Label</h1>",
        "<p>Synthetic C18.1 comparison · Opening book £3,650,000 · Day 186 repayment £1,460,000 · +100 bp mortgage / +75 bp savings.</p>",
        "<table><thead><tr><th>Regime</th><th>Base Y1 (£)</th><th>Annual ΔNII (£)</th><th>Diff vs Run-off (£)</th><th>Two-Year ΔEV (£)</th></tr></thead><tbody>",
    ]
    base_dnii = results["regimes"]["runoff_internal"]["dnii_y1"]
    for k, reg in results["regimes"].items():
        diff = reg["dnii_y1"] - base_dnii
        lines.append(
            f"<tr><td>{d['replacement_regimes'][k]['label']}</td>"
            f"<td>{float(reg['base_y1']):,.2f}</td>"
            f"<td>{float(reg['dnii_y1']):+,.2f}</td>"
            f"<td>{float(diff):+,.2f}</td>"
            f"<td>{float(reg['dev']):+,.2f}</td></tr>"
        )
    lines.append("</tbody></table></html>")
    Path("evidence/compare18.html").write_text("\n".join(lines), encoding="utf-8")


def run() -> dict:
    d = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    if d["id"] != "C18.1":
        raise ValueError("unexpected fixture id")

    df = {k: F(v) for k, v in d["discount_factors"].items()}
    regimes = {}
    for key, spec in d["replacement_regimes"].items():
        res = compute_regime(
            opening=d["opening_principal"],
            repayment=d["repayment_amount"],
            payment_day=d["payment_day"],
            savings_offer_bp=d["savings_offer_bp"],
            rep_amount=spec["replacement_amount"],
            rep_asset_base=spec["replacement_asset_bp_base"],
            rep_asset_shock=spec["replacement_asset_bp_shock"],
            rep_fund_base=spec["replacement_funding_bp_base"],
            rep_fund_shock=spec["replacement_funding_bp_shock"],
            growth_amount=spec.get("growth_amount", 0),
            growth_asset_base=spec.get("growth_asset_bp_base", 0),
            growth_asset_shock=spec.get("growth_asset_bp_shock", 0),
            growth_fund_base=spec.get("growth_funding_bp_base", 0),
            growth_fund_shock=spec.get("growth_funding_bp_shock", 0),
            year_days=d["year_days"],
            df_base_y1=df["base_y1"],
            df_base_y2=df["base_y2"],
            df_shock_y1=df["shock_y1"],
            df_shock_y2=df["shock_y2"],
        )
        oracle = independent_regime_oracle(
            opening=d["opening_principal"],
            repayment=d["repayment_amount"],
            payment_day=d["payment_day"],
            savings_offer_bp=d["savings_offer_bp"],
            rep_amount=spec["replacement_amount"],
            rep_asset_base=spec["replacement_asset_bp_base"],
            rep_asset_shock=spec["replacement_asset_bp_shock"],
            rep_fund_base=spec["replacement_funding_bp_base"],
            rep_fund_shock=spec["replacement_funding_bp_shock"],
            growth_amount=spec.get("growth_amount", 0),
            growth_asset_base=spec.get("growth_asset_bp_base", 0),
            growth_asset_shock=spec.get("growth_asset_bp_shock", 0),
            growth_fund_base=spec.get("growth_funding_bp_base", 0),
            growth_fund_shock=spec.get("growth_funding_bp_shock", 0),
        )
        for field in ("base_y1", "shock_y1", "dnii_y1", "base_y2", "shock_y2", "dnii_y2", "pv_base", "pv_shock", "dev"):
            if res[field] != oracle[field]:
                raise AssertionError(f"oracle mismatch on {key}.{field}")
        regimes[key] = res

    # Cross-check Field End Ch 17 exact continuity
    ch17 = surface17.cell(1460000, 186, 75, 1, "internal")
    assert regimes["runoff_internal"]["dnii_y1"] == ch17["ire"] == F(7325)
    assert regimes["runoff_internal"]["dev"] == ch17["evs"] == F(35849, 4)

    # Gate checks: internal vs EU, internal vs Basel consultation, harmonised rerun
    gate_internal_vs_eu = evaluate_comparison(
        d["frameworks"]["internal_field_end"],
        d["frameworks"]["eu_2024_856"],
        purpose="decision_comparison",
    )
    gate_vs_consult = evaluate_comparison(
        d["frameworks"]["basel_srp31_srp98_2026"],
        d["frameworks"]["basel_p2_consult_2026_11"],
        purpose="regulatory_reporting",
    )
    harmonised_a = dict(d["frameworks"]["internal_field_end"], replacement="Constant balance sheet (like-for-like)")
    harmonised_b = dict(harmonised_a, vintage="F17.1-harmonised-rerun")
    gate_harmonised = evaluate_comparison(
        harmonised_a,
        harmonised_b,
        purpose="harmonised_experiment",
        controlled_rerun=True,
    )

    eba_nmd = {k: evaluate_eba_nmd_cap(v) for k, v in d["eba_nmd_cases"].items()}
    inr_res = evaluate_inr_repricing(d["inr_book"])
    group_res = evaluate_cross_border_group(d["cross_border_group"])

    # Compute exact keys for reg_a and reg_b assessments
    assess = {}
    for ak, spec in d["assessments"].items():
        r_runoff = compute_regime(
            spec["opening_principal"], spec["repayment_amount"], spec["payment_day"], spec["savings_offer_bp"],
            0, 0, 0, 0, 0
        )
        r_const = compute_regime(
            spec["opening_principal"], spec["repayment_amount"], spec["payment_day"], spec["savings_offer_bp"],
            spec["repayment_amount"], spec["replacement_asset_bp_base"], spec["replacement_asset_bp_shock"],
            spec["replacement_funding_bp_base"], spec["replacement_funding_bp_shock"]
        )
        r_alt = compute_regime(
            spec["opening_principal"], spec["repayment_amount"], spec["payment_day"], spec["savings_offer_bp"],
            spec["repayment_amount"], spec["alt_asset_bp_base"], spec["alt_asset_bp_shock"],
            spec["alt_funding_bp_base"], spec["alt_funding_bp_shock"]
        )
        assess[ak] = {
            "runoff": r_runoff,
            "constant_retail": r_const,
            "constant_wholesale_fixed": r_alt,
            "diff_const_minus_runoff": r_const["dnii_y1"] - r_runoff["dnii_y1"],
            "diff_alt_minus_runoff": r_alt["dnii_y1"] - r_runoff["dnii_y1"],
        }

    results = {
        "fixture_id": d["id"],
        "regimes": regimes,
        "gates": {
            "internal_vs_eu": gate_internal_vs_eu,
            "basel_effective_vs_consultation": gate_vs_consult,
            "controlled_harmonised_rerun": gate_harmonised,
        },
        "eba_nmd_cap": eba_nmd,
        "inr_repricing": inr_res,
        "cross_border_group": group_res,
        "assessments": assess,
    }
    write_outputs(results, d)
    return results


if __name__ == "__main__":
    out = run()
    for k, v in out["regimes"].items():
        print(f"{k}: base1={float(v['base_y1']):,.2f} dnii1={float(v['dnii_y1']):+,.2f} dev={float(v['dev']):+,.2f}")
