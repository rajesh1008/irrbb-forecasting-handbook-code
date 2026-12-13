from decimal import Decimal as D

def nii(asset_rate, deposit_rate):
    return D("100") * asset_rate - D("80") * deposit_rate

base = nii(D("0.05"), D("0.02"))
fast_reset = nii(D("0.06"), D("0.025"))
late_reset = nii(D("0.05"), D("0.025"))
assert (base, fast_reset - base, late_reset - base) == (D("3.4"), D("0.6"), D("-0.4"))
print(f"Base NII {base:.2f}m; shock impact with fast/late reset {fast_reset-base:+.2f}m / {late_reset-base:+.2f}m")
