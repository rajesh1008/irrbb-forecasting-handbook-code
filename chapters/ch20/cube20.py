"""Chapter 20 · Result cube schema, business-key collision proofs, and aggregation axis guardrails."""
from __future__ import annotations

from fractions import Fraction as F
from pathlib import Path
import json
import sqlite3

SCHEMA_PATH = Path("cube20.sql")
DB_PATH = Path("evidence/cube20.sqlite")


def build_cube_db(db_path: Path = DB_PATH) -> dict:
    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(str(db_path))
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

    # Insert two distinct forecast origins (March 2026 vs June 2026) and two balance policies (runoff vs constant)
    headers = [
        ("C20-MAR-RUN", "2026-03-31T18:00:00Z", "runoff", "BASE-2026Q1", "MEREFORD_UK", "GBP", "M1", "v1.0", "SRV-101"),
        ("C20-JUN-RUN", "2026-06-30T18:00:00Z", "runoff", "BASE-2026Q2", "MEREFORD_UK", "GBP", "M1", "v1.0", "SRV-102"),
        ("C20-MAR-CON", "2026-03-31T18:00:00Z", "constant", "BASE-2026Q1", "MEREFORD_UK", "GBP", "M1", "v1.0", "SRV-103"),
    ]
    conn.executemany("INSERT INTO run_header VALUES (?,?,?,?,?,?,?,?,?)", headers)

    # Disjoint products under C20-MAR-RUN (amounts in pence / minor units: £1 = 100)
    flow_rows = [
        ("C20-MAR-RUN", "2026-03-31T18:00:00Z", "2026-12-31", 12, "runoff", "UP_100", "BASE-2026Q1", "MEREFORD_UK", "GBP", "DELTA_NII", "MORTGAGE", "M1", "v1.0", 2930000),
        ("C20-MAR-RUN", "2026-03-31T18:00:00Z", "2026-12-31", 12, "runoff", "UP_100", "BASE-2026Q1", "MEREFORD_UK", "GBP", "DELTA_NII", "SAVINGS", "M1", "v1.0", -2197500),
        ("C20-JUN-RUN", "2026-06-30T18:00:00Z", "2026-12-31", 12, "runoff", "UP_100", "BASE-2026Q2", "MEREFORD_UK", "GBP", "DELTA_NII", "MORTGAGE", "M1", "v1.0", 3100000),
        ("C20-JUN-RUN", "2026-06-30T18:00:00Z", "2026-12-31", 12, "runoff", "UP_100", "BASE-2026Q2", "MEREFORD_UK", "GBP", "DELTA_NII", "SAVINGS", "M1", "v1.0", -2250000),
        ("C20-MAR-CON", "2026-03-31T18:00:00Z", "2026-12-31", 12, "constant", "UP_100", "BASE-2026Q1", "MEREFORD_UK", "GBP", "DELTA_NII", "MORTGAGE", "M1", "v1.0", 3650000),
        ("C20-MAR-CON", "2026-03-31T18:00:00Z", "2026-12-31", 12, "constant", "UP_100", "BASE-2026Q1", "MEREFORD_UK", "GBP", "DELTA_NII", "SAVINGS", "M1", "v1.0", -2737500),
    ]
    conn.executemany("INSERT INTO flow_cell VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", flow_rows)

    # Stock rows (risk_horizon MUST be 0 for point-in-time stocks)
    stock_rows = [
        ("C20-MAR-RUN", "2026-03-31T18:00:00Z", "2026-12-31", 0, "runoff", "UP_100", "BASE-2026Q1", "MEREFORD_UK", "GBP", "DELTA_EVE", "PORTFOLIO", "M1", "v1.0", 896225),
        ("C20-JUN-RUN", "2026-06-30T18:00:00Z", "2026-12-31", 0, "runoff", "UP_100", "BASE-2026Q2", "MEREFORD_UK", "GBP", "DELTA_EVE", "PORTFOLIO", "M1", "v1.0", 912500),
    ]
    conn.executemany("INSERT INTO stock_cell VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", stock_rows)

    # Rate rows storing numerator and denominator separately so ratios are never naively averaged
    rate_rows = [
        ("C20-MAR-RUN", "2026-03-31T18:00:00Z", "2026-12-31", 12, "runoff", "BASE", "BASE-2026Q1", "MEREFORD_UK", "GBP", "NIM_BP", "MORTGAGE_A", "M1", "v1.0", 40000000, 100000000),
        ("C20-MAR-RUN", "2026-03-31T18:00:00Z", "2026-12-31", 12, "runoff", "BASE", "BASE-2026Q1", "MEREFORD_UK", "GBP", "NIM_BP", "MORTGAGE_B", "M1", "v1.0", 6000000, 20000000),
    ]
    conn.executemany("INSERT INTO rate_cell VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", rate_rows)
    conn.commit()

    # Query valid rollup
    rollups = [
        dict(zip(["cube_id", "origin_at", "projection_date", "risk_horizon", "balance_policy", "scenario_id", "total_gbp"], [r[0], r[1], r[2], r[3], r[4], r[5], str(F(r[13], 100))]))
        for r in conn.execute("SELECT * FROM v_valid_product_flow_rollup ORDER BY cube_id").fetchall()
    ]

    # Proof 1: duplicate business key rejected
    duplicate_rejected = False
    try:
        conn.execute("INSERT INTO flow_cell VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", flow_rows[0])
    except sqlite3.IntegrityError:
        duplicate_rejected = True

    # Proof 2: mixed origin cannot attach to wrong cube_id header
    mixed_origin_rejected = False
    try:
        bad = list(flow_rows[2])
        bad[0] = "C20-MAR-RUN"  # June origin row pointing to March header
        conn.execute("INSERT INTO flow_cell VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", bad)
    except sqlite3.IntegrityError:
        mixed_origin_rejected = True

    # Proof 3: non-zero risk_horizon rejected on stock table
    stock_horizon_rejected = False
    try:
        bad_stock = list(stock_rows[0])
        bad_stock[3] = 12
        conn.execute("INSERT INTO stock_cell VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", bad_stock)
    except sqlite3.IntegrityError:
        stock_horizon_rejected = True

    # Proof 4: ratio of sums vs average of ratios
    r_rows = conn.execute("SELECT numerator_minor, denominator_minor FROM rate_cell").fetchall()
    ratio_of_sums = F(sum(a for a, _ in r_rows), sum(b for _, b in r_rows))
    avg_of_ratios = sum(F(a, b) for a, b in r_rows) / len(r_rows)

    conn.close()
    res = {
        "rollups": rollups,
        "duplicate_key_rejected": duplicate_rejected,
        "mixed_origin_header_rejected": mixed_origin_rejected,
        "stock_nonzero_horizon_rejected": stock_horizon_rejected,
        "ratio_of_sums": ratio_of_sums,
        "avg_of_ratios": avg_of_ratios,
        "ratio_distortion": avg_of_ratios - ratio_of_sums,
        "invalid_cross_origin_sum_warning": "Summing C20-MAR-RUN (+7,325) + C20-JUN-RUN (+8,500) = +15,825 mixes two forecast origins and is forbidden.",
    }
    Path("evidence/cube20.json").write_text(json.dumps(res, default=str, indent=2) + "\n", encoding="utf-8")
    return res


if __name__ == "__main__":
    out = build_cube_db()
    print("Rollups:", out["rollups"])
    print("Guards:", out["duplicate_key_rejected"], out["mixed_origin_header_rejected"], out["stock_nonzero_horizon_rejected"])
