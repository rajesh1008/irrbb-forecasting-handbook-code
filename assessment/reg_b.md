# Changed reassessment · Regulatory crosswalk packet B (`reg_b`)

Allow 35 minutes after reviewing feedback on `reg_a`. Keep `assessment/reg_key.md` closed.

## Changed inputs

Keep the same £3,650,000 opening book, 6.00% base mortgages, 2.00% base savings, +100 bp mortgage shock, £1,095,000 internal repayment, and two-year discount factors (0.96/0.92 base; 0.95/0.90 shocked) from `reg_a`, with two controlled changes:

1. The internal repayment moves from day 146 to the opening of **day 220** (219 days on the full book; 146 days on the post-repayment book).
2. The immediate retail savings offer increases from 60 bp to **80 bp** (costing 2.80% under the shock; replacement retail savings under the constant retail pack also cost 2.00% base / 2.80% shocked).

The constant wholesale-fixed pack retains 5.50% base / 5.50% shocked mortgage pricing and 3.50% base / 4.50% shocked wholesale funding on the £1,095,000 replacement leg from day 220.

## Required tasks

1. Recompute Year-1 base NII, Year-1 ΔNII, Year-2 ΔNII and two-year ΔEV for all three packs, showing the exact two-segment arithmetic.
2. Explain why the two-year ΔEV of the constant wholesale-fixed pack flips sign while its Year-1 ΔNII remains positive.
3. Suppose a fourth spreadsheet returns the exact same Year-1 ΔNII as the runoff pack by applying an undocumented wholesale hedge. Explain why numerical equality fails the comparison gate and record the mandatory disposition.
