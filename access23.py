"""Chapter 23 · Row-level entity entitlements across dashboard, underlying data, and export."""
from __future__ import annotations

from pathlib import Path
import json
import sqlite3

DATA = [
    ("MEREFORD_UK", "MORTGAGE", 3300000),
    ("MEREFORD_UK", "SAVINGS", -1100000),
    ("MEREFORD_EU", "MORTGAGE", 1200000),
    ("MEREFORD_EU", "SAVINGS", -2921250),
    ("MEREFORD_IN", "CORPORATE", 694000),
]

ENTITLEMENTS = {
    "uk_analyst": ("MEREFORD_UK",),
    "eu_analyst": ("MEREFORD_EU",),
    "group_cro": ("MEREFORD_UK", "MEREFORD_EU", "MEREFORD_IN"),
}


def query_surface(conn: sqlite3.Connection, user: str, surface: str, enforce_rls: bool = True) -> dict:
    if user not in ENTITLEMENTS:
        raise PermissionError(f"Unknown identity: {user}")
    allowed = ENTITLEMENTS[user]
    if enforce_rls:
        placeholders = ",".join("?" for _ in allowed)
        rows = conn.execute(
            f"SELECT entity_id, product_id, delta_gbp FROM cell_rls WHERE entity_id IN ({placeholders}) ORDER BY entity_id, product_id",
            allowed,
        ).fetchall()
    else:
        # Deliberate broken export path omitting entity scope filter!
        rows = conn.execute("SELECT entity_id, product_id, delta_gbp FROM cell_rls ORDER BY entity_id, product_id").fetchall()
    return {
        "user": user,
        "surface": surface,
        "entities_visible": sorted({r[0] for r in rows}),
        "row_count": len(rows),
        "total_delta_gbp": sum(r[2] for r in rows),
        "rows": [list(r) for r in rows],
    }


def run() -> dict:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE cell_rls(entity_id TEXT, product_id TEXT, delta_gbp INTEGER)")
    conn.executemany("INSERT INTO cell_rls VALUES (?,?,?)", DATA)

    audit = {}
    for user in ENTITLEMENTS:
        dash = query_surface(conn, user, "dashboard", enforce_rls=True)
        under = query_surface(conn, user, "underlying_data", enforce_rls=True)
        exp = query_surface(conn, user, "csv_export", enforce_rls=True)
        assert dash["rows"] == under["rows"] == exp["rows"]
        assert dash["total_delta_gbp"] == under["total_delta_gbp"] == exp["total_delta_gbp"]
        audit[user] = {
            "allowed_entities": list(ENTITLEMENTS[user]),
            "dashboard_total_gbp": dash["total_delta_gbp"],
            "underlying_total_gbp": under["total_delta_gbp"],
            "export_total_gbp": exp["total_delta_gbp"],
            "surfaces_identical": (dash["rows"] == under["rows"] == exp["rows"]),
            "row_count": dash["row_count"],
        }

    # Negative test: demonstrate broken export leak and group-total inference attack
    broken_export = query_surface(conn, "uk_analyst", "csv_export_BROKEN", enforce_rls=False)
    group_total = audit["group_cro"]["dashboard_total_gbp"]
    uk_total = audit["uk_analyst"]["dashboard_total_gbp"]
    inferred_other_entities = group_total - uk_total  # If UK user sees group_total, they deduce EU+IN = -1,027,250!

    conn.close()
    res = {
        "identities": audit,
        "broken_export_leak_detected": broken_export["row_count"] != audit["uk_analyst"]["row_count"],
        "inference_attack_blocked_rule": "Never display consolidated Group grand totals to single-entity users; UK user observing Group total (+1,172,750) minus UK (+2,200,000) would infer EU+IN (-1,027,250).",
        "inferred_non_uk_total_if_leaked": inferred_other_entities,
    }
    Path("evidence/access23.json").write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    return res


if __name__ == "__main__":
    out = run()
    for u, v in out["identities"].items():
        print(u, v["dashboard_total_gbp"], "identical=", v["surfaces_identical"])
