# Assessor key · Sixth practical examination & Capstone defence (`exam6_a` and `exam6_b`)

## Key for `exam6_a`
1. **Role 1 — Five-cell hand check under `CURVE-V2` (+125 bp, beta 50%):**
   - `CELL-1 (BASE_NII_12M_CONST)`: `£100m × 5% - £80m × 2% = £3,400,000`.
   - `CELL-2 (SHOCK_NII_12M_CONST)`: `£100m × 6.25% - £80m × 2.625% = £6,250,000 - £2,100,000 = £4,150,000`.
   - `CELL-3 (DELTA_NII_12M_CONST)`: `£4,150,000 - £3,400,000 = +£750,000`.
   - `CELL-4 (DELTA_NII_12M_RUNOFF_Q1)`: `(£100m × 1.25%)/4 - £80m × 0.625% = £312,500 - £500,000 = -£187,500`.
   - `CELL-5 (DELTA_EV_2Y_CONST)`: Base PV = `(0.96+0.92)×£3,400,000 = £6,392,000`; Shock PV = `(0.95+0.90)×£4,150,000 = £7,677,500`; `ΔEV = +£1,285,500`.
   - **Constant base NII with moving IRE/EVE:** Swapping £20m floating growth for 5-year fixed loans at the identical 6.00% coupon leaves Year-1 base NII unchanged at £4.40m, while eliminating +100 bp Year-1 repricing on £20m (`-£200,000` IRE) and adding 4.25 years of asset duration (`-£850,000` ΔEVE).
2. **Role 2 — Trace:** Revoke `CURVE-V1` (`SUPERSEDED_BEFORE_RELEASE`); regenerate chart & commentary together under `CURVE-V2` verifying identical SHA-256 hash before live pointer flip; reject `CH-LEAK` on `curve_1y_revised_t1` (`08:10Z > 18:00Z` prior close) and retain Champion (`2.5 bp < 4.0 bp` clean MAE).
3. **Role 3 — Four defence questions (Full-credit / Plausible partial / Consequential error):**
   - **(a) Evidence reversing release:** *Full credit:* verified audience mismatch, missing controller sign-off, or late curve revision after hash seal. *Partial:* "a model error." *Consequential error:* "if a stakeholder dislikes the direction of the number."
   - **(b) Least reliable result:** *Full credit:* `CELL-5` (multi-year ΔEV) and conditional tail surrogate outputs where behavioural deposit betas and rate floors/caps drive non-linear tail error (`leakage26.py`). *Partial:* "long-term forecasts." *Consequential error:* claiming deterministic Day-1 base accrual is least reliable.
   - **(c) 10× smaller institution:** *Full credit:* replace Tableau Server with `offline28.py` HTML viewer preserving identical SQL/Cube definitions, document 3 licensed-only gaps (VizQL cache, SSO export tokens, REST load latency), retain all 16 crosswalk fields and atomic chart+commentary hashes. *Partial:* "use Excel instead." *Consequential error:* dropping version control or crosswalk checks because the bank is small.
   - **(d) Unsafe to automate:** *Full credit:* statutory jurisdiction applicability (`effective_version`), promotion sign-off overriding unexplained drift, and live release authority under disputed evidence. *Partial:* "final reporting." *Consequential error:* letting an LLM assistant promote a model or publish a workbook autonomously.
4. **Change Card 6A:**
   - **Beta 50% -> 65% (+125 bp):** `CELL-1` stays **invariant (`£3,400,000`)** because beta governs rate-shock response only! Recompute `CELL-2` (`£4,000,000`), `CELL-3` (`+£600,000`), `CELL-4` (`-£337,500`), `CELL-5` (`+£1,008,000`).
   - **India transfer:** *Reused code:* exact rational accounting, 16-field crosswalk gate, atomic release board, SQL cube key constraints. *Configuration changes:* currency `INR`, Act/365F, RBI shock grid (`+250 bp`), Capital Funds denominator. *Fresh design required:* RBI ALM Directions 2025 TGA slotting by `min(repricing_days, maturity_days)`, DGA modified-duration MVE calculation, CASA core/volatile split, and keeping 2023 RBI IRRBB circular tagged `COMMENCEMENT_PENDING`.

## Key for `exam6_b`
- Base NII = `€200m×4.5% - €160m×1.5% = €6.60m`. Shock +200 bp (45% beta = +90 bp) = `€200m×6.5% - €160m×2.4% = €13.00m - €3.84m = €9.16m` (`ΔNII = +€2.56m`). Q1-Runoff `ΔNII = €4m/4 - €1.44m = -€0.44m`. 2Y ΔEV = `(0.94+0.88)×9.16m - (0.96+0.92)×6.60m = €16.6712m - €12.4080m = +€4.2632m`.
- Beta 60%: Base NII invariant at `€6.60m`; Shock NII drops to `€8.68m` (`ΔNII = +€2.08m`); Q1-Runoff drops to `-€0.92m`; 2Y ΔEV drops to `+€3.3896m`.
