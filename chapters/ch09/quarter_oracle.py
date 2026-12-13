from fractions import Fraction as F

def shock_effect(balances):
    assert len(balances) == 4
    return sum((principal * F(1, 100) - 80 * F(1, 200)) / 4 for principal in balances)

runoff = shock_effect([100, 0, 0, 0])
constant = shock_effect([100, 100, 100, 100])
assert runoff == F(-15, 100) and constant == F(60, 100)
print(f"Runoff {float(runoff):+.2f}m, constant {float(constant):+.2f}m")
