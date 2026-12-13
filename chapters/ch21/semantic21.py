"""Chapter 21 · Tableau semantic design, ratio-of-sums vs average-of-ratios, and order of operations."""
from __future__ import annotations

from fractions import Fraction as F
from pathlib import Path
import json
import sqlite3

ROWS = [
    {"entity": "UK_RETAIL", "currency": "GBP", "product": "UK_MORTGAGE", "nii_gbp": 4000000, "assets_gbp": 100000000},
    {"entity": "UK_CORP", "currency": "GBP", "product": "UK_CORPORATE", "nii_gbp": 600000, "assets_gbp": 20000000},
    {"entity": "EU_RETAIL", "currency": "GBP", "product": "EU_MORTGAGE_GBP_EQ", "nii_gbp": 2000000, "assets_gbp": 80000000},
]


def compute_semantic_checks() -> dict:
    # 1. Ratio of sums vs average of ratios
    total_nii = sum(r["nii_gbp"] for r in ROWS)
    total_assets = sum(r["assets_gbp"] for r in ROWS)
    ratio_of_sums = F(total_nii, total_assets)  # 6.6m / 200m = 33/1000 = 3.30%
    individual_ratios = [F(r["nii_gbp"], r["assets_gbp"]) for r in ROWS]
    avg_of_ratios = sum(individual_ratios) / len(individual_ratios)  # (4% + 3% + 2.5%)/3 = 3.1667%

    # 2. Tableau Order of Operations simulation for restricted UK user (sees UK_RETAIL + UK_CORP only)
    uk_entities = {"UK_RETAIL", "UK_CORP"}
    visible_rows = [r for r in ROWS if r["entity"] in uk_entities]

    # Wrong: FIXED LOD evaluated BEFORE ordinary Dimension filter -> leaks global 200m denominator!
    fixed_before_dim_denom = sum(r["assets_gbp"] for r in ROWS)
    uk_nii = sum(r["nii_gbp"] for r in visible_rows)
    uk_assets = sum(r["assets_gbp"] for r in visible_rows)
    wrong_nim_under_dim_filter = F(uk_nii, fixed_before_dim_denom)  # 4.6m / 200m = 2.30% (WRONG!)

    # Right: Context / Data-Source filter evaluated BEFORE FIXED LOD -> visible 120m denominator!
    correct_nim_under_context_filter = F(uk_nii, uk_assets)  # 4.6m / 120m = 23/600 = 3.8333% (RIGHT!)

    # 3. Independent SQLite SQL rebuild for restricted UK user
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE book(entity TEXT, currency TEXT, product TEXT, nii_gbp INTEGER, assets_gbp INTEGER)")
    conn.executemany(
        "INSERT INTO book VALUES (:entity,:currency,:product,:nii_gbp,:assets_gbp)", ROWS
    )
    sql_nii, sql_assets = conn.execute(
        "SELECT SUM(nii_gbp), SUM(assets_gbp) FROM book WHERE entity IN ('UK_RETAIL','UK_CORP')"
    ).fetchone()
    conn.close()
    assert F(sql_nii, sql_assets) == correct_nim_under_context_filter

    blueprint = {
        "workbook_name": "IRRBB_Executive_and_Treasury_v21",
        "order_of_operations_rule": "Extract -> Data Source -> Context -> FIXED LOD -> Dimension -> INCLUDE/EXCLUDE -> Measure",
        "calculated_fields": [
            {"name": "Portfolio_NIM", "formula": "SUM([nii_gbp]) / SUM([assets_gbp])", "aggregation_rule": "NON_ADDITIVE_RECALCULATE_AT_DRILLDOWN"},
            {"name": "Visible_Entity_Denominator", "formula": "{FIXED [currency] : SUM([assets_gbp])}", "required_filter_tier": "CONTEXT_OR_DATA_SOURCE_ENTITLEMENT"},
            {"name": "Delta_NII_12M", "formula": "SUM(IF [metric_id]='DELTA_NII' THEN [amount_gbp] END)", "aggregation_rule": "ADDITIVE_ONLY_WITHIN_SINGLE_ORIGIN_SNAPSHOT_HORIZON_SCENARIO_POLICY"},
        ],
        "sheets": ["Executive_Summary", "Desk_Drilldown", "Horizon_and_Policy_Audit"],
    }

    res = {
        "ratio_of_sums_pct": ratio_of_sums * 100,
        "avg_of_ratios_pct": avg_of_ratios * 100,
        "ratio_distortion_bp": (ratio_of_sums - avg_of_ratios) * 10000,
        "uk_visible_nii_gbp": uk_nii,
        "uk_visible_assets_gbp": uk_assets,
        "leaked_global_assets_gbp": fixed_before_dim_denom,
        "wrong_fixed_before_dim_nim_pct": wrong_nim_under_dim_filter * 100,
        "correct_context_filter_nim_pct": correct_nim_under_context_filter * 100,
        "sql_reconciled_nim_pct": F(sql_nii, sql_assets) * 100,
        "blueprint": blueprint,
    }
    Path("evidence/semantic21.json").write_text(json.dumps(res, default=str, indent=2) + "\n", encoding="utf-8")
    Path("evidence/tableau_blueprint21.json").write_text(json.dumps(blueprint, indent=2) + "\n", encoding="utf-8")
    return res


if __name__ == "__main__":
    out = compute_semantic_checks()
    print(f"Ratio of sums: {float(out['ratio_of_sums_pct']):.4f}% vs Avg of ratios: {float(out['avg_of_ratios_pct']):.4f}%")
    print(f"UK NIM (wrong dim): {float(out['wrong_fixed_before_dim_nim_pct']):.4f}% vs (context/SQL): {float(out['correct_context_filter_nim_pct']):.4f}%")
