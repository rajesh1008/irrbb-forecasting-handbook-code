"""Chapter 29 · Committee challenge: reversing growth across horizons & constant base NII with moving conditional IRE."""
from __future__ import annotations

from fractions import Fraction as F
from pathlib import Path
import json


def run() -> dict:
    # Demonstrate how conditional IRE moves sharply while projected base NII stays CONSTANT!
    # Portfolio: £100m loans @ 6% funded by £80m deposits @ 2% + £20m free equity -> Base NII = £4.40m in BOTH plans!
    # Plan A (Floating growth cohort): £20m maturing fixed loan replaced by £20m FLOATING loan @ 6% (+100 bp shock)
    # Plan B (Fixed growth cohort): £20m maturing fixed loan replaced by £20m 5-YEAR FIXED loan @ 6% (0 bp Year-1 shock, 4.5 yr duration!)
    # Remaining £80m loans are floating (+100 bp shock); £80m deposits have 50% beta (+50 bp shock).
    base_nii_a = F(100 * 6 - 80 * 2, 100)  # £4.40m
    base_nii_b = F(100 * 6 - 80 * 2, 100)  # £4.40m (IDENTICAL base NII!)

    # Conditional +100 bp shock Year-1 ΔNII (IRE)
    ire_plan_a = F(100 * 100 - 80 * 50, 10000)  # +£0.60m (+£600,000)
    ire_plan_b = F(80 * 100 - 80 * 50, 10000)   # +£0.40m (+£400,000) -> drops £200,000 despite identical base NII!

    # Conditional +100 bp shock Economic Value (EVS, approx duration -D * P * Δr)
    # Floating cohort duration ~0.25 yr; 5-yr fixed cohort duration ~4.50 yr; other £80m floating ~0.25 yr; deposits ~2.0 yr
    deve_plan_a = -(F(100) * F(25, 100) - F(80) * F(2)) * F(1, 100)  # +£1.35m
    deve_plan_b = -(F(80) * F(25, 100) + F(20) * F(45, 10) - F(80) * F(2)) * F(1, 100)  # +£0.50m (drops £0.85m!)

    res = {
        "plan_a_floating_growth": {"base_nii_m": base_nii_a, "ire_m": ire_plan_a, "deve_m": deve_plan_a},
        "plan_b_fixed_growth": {"base_nii_m": base_nii_b, "ire_m": ire_plan_b, "deve_m": deve_plan_b},
        "base_nii_identical": base_nii_a == base_nii_b,
        "ire_shift_m": ire_plan_b - ire_plan_a,
        "deve_shift_m": deve_plan_b - deve_plan_a,
        "committee_insight": "Replacing £20m of floating growth with 5-year fixed loans at the exact same 6.00% coupon leaves projected base NII unchanged at £4.40m while cutting conditional IRE by £200,000 and cutting conditional ΔEVE by £850,000.",
    }
    Path("evidence/challenge29.json").write_text(json.dumps(res, default=str, indent=2) + "\n", encoding="utf-8")
    return res


if __name__ == "__main__":
    out = run()
    print("Base identical:", out["base_nii_identical"], "| IRE shift:", out["ire_shift_m"], "| EVE shift:", out["deve_shift_m"])
