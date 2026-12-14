# Sixth practical examination & Capstone three-role defence (`exam6_a`)

Allow 90 minutes. The candidate plays **three roles in sequence** (Analyst on paper -> Engineer on trace -> Independent Reviewer challenging sign-off) and submits a one-page beginner teaching note. Mid-way through the defence, the examiner switches jurisdiction and removes a familiar assumption (Change Card 6A). Keep `assessment/exam6_key.md` closed.

## Capstone packet
You are advising an unfamiliar cross-border institution (**Caledonia & Mumbai Banking Group**) preparing its capstone forecast release (`CAPSTONE-B04-2026-FINAL`):
- Opening UK book: £100m floating loans at 5.00%, £80m retail deposits at 2.00%, £20m free funding.
- Initially staged extract `CURVE-V1` used a +100 bp shock and 50% deposit beta (`CELL-1 Base £3,400,000`; `CELL-2 Shock £4,000,000`; `CELL-3 Const ΔNII +£600,000`; `CELL-4 Q1-Runoff ΔNII -£150,000`; `CELL-5 2Y ΔEV +£1,008,000`).
- Ten minutes before committee publication, a **late curve correction** arrives revising the shock to **+125 bp** (`CURVE-V2`).
- Separately, a challenger model `CH-LEAK` beat the champion on historical backtests (1.5 bp vs 2.5 bp MAE), but feature timestamp audit reveals `curve_1y_revised_t1` arrived at `2026-04-01T08:10:00Z` after the `2026-03-31T18:00:00Z` origin cutoff; on matched as-of folds `CH-LEAK` scores 4.0 bp MAE.
- A director asks why replacing £20m of floating growth with £20m of 5-year fixed loans at the exact same 6.00% coupon could change conditional IRRBB risk if projected base NII stays flat at £4.40m.

## Required three-role deliverables
1. **Role 1 (Analyst on paper):** Recompute all 5 cells under `CURVE-V2` (+125 bp, beta 50%) independently by hand, reconcile the constant vs Q1-runoff sign difference, and explain in plain words how replacing £20m floating growth with 5-year fixed loans at 6.00% keeps base NII constant (£4.40m) while cutting IRE by £200,000 and ΔEVE by £850,000.
2. **Role 2 (Engineer on trace):** Trace the exact revocation of staged `CURVE-V1`, atomic regeneration and hash matching of chart + commentary for `CURVE-V2`, and look-ahead leakage diagnosis rejecting `CH-LEAK`.
3. **Role 3 (Independent Reviewer):** Answer all four uncomfortable defence questions: (a) What evidence would reverse your release decision? (b) Which single result in the dossier is least reliable? (c) What changes if the institution shrinks by a factor of ten (transferring to an offline local viewer)? (d) Which exact decision must never be automated?

### Change card 6A (examiner interrupts halfway through defence!)
1. **Assumption removal:** Deposit beta jumps from **50% to 65%** on the revised +125 bp curve. Predict BEFORE recalculating which of the 5 cells MUST be recomputed and which cell stays invariant, then compute all 5 revised numbers.
2. **Jurisdiction switch:** Transfer the release to the group's **India-based commercial bank** (INR 1,000m book under RBI ALM Directions 2025): explain what code is reused, what configuration changes, and which assumption requires a fresh design (specifically repricing vs maturity date TGA slotting and deferred commencement of the 2023 RBI IRRBB circular).
