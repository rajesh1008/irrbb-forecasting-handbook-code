# Assessor key · Fourth practical examination (`exam4_a` and `exam4_b`)

Withhold from candidates until after submission.

## Key for `exam4_a`

1. **Quantitative decomposition:** On £100m loans (+100 bp = `+£1,000,000`) and £80m savings:
   - Champion `M1` (beta 50%): `£1,000,000 - £400,000 = +£600,000`.
   - Challenger `M2` (beta 73%): `£1,000,000 - £584,000 = +£416,000`.
   - Pure model-driven delta = **`-£184,000`** (`-23` percentage points × £80m × 100 bp), 100% unexplained (`£184,000 > £50,000` governance threshold).
2. **Six independent blockers:**
   - **Rate-turn failure (Investigation 5):** `M2` beats `M1` on overall MAE (`2.60 < 3.20 bp`) solely due to calm months (`1.0` vs `3.0 bp`), but fails catastrophically on the turning regime (`9.0 > 4.5 bp` max turn MAE).
   - **Unexplained risk drift:** `£184,000 > £50,000` limit with blank attribution memo -> `ESCALATED_UNEXPLAINED_DRIFT`.
   - **Segregation of duties violation:** `alice.modeller` self-validated -> `REJECTED_INDEPENDENCE`.
   - **Relational cube integrity violation:** June `origin_at` attached to March header `C20-MAR-RUN` violates composite foreign key (`cube20.sql`), and blank `balance_policy` fails `CHECK` constraint (`HOLD_EVIDENCE_REQUIRED`).
   - **Invalid regulatory assertion:** 9 November 2026 BCBS Pillar 2 document is `CONSULTATION_NOT_EFFECTIVE` (comment deadline 9 February 2027), never binding law requiring promotion of a lower-mean model.
3. **Disposition & rollback:** **HOLD / REJECT PROMOTION.** Unstage `M2`, restore immutable `M1` snapshot, and verify SHA-256 parity against `champion_digest` (`+£600,000` ΔNII restored).
4. **Change card 4A (`M2b`):** **Disposition does NOT reverse — STILL HOLD (`ESCALATED_UNEXPLAINED_DRIFT`).** Even though `M2b` beats `M1` on BOTH overall MAE (`2.2 < 3.2 bp`) AND turn MAE (`3.0 < 4.5 bp`) and has independent validation, its `-£96,000` ΔNII drift (`+£504,000 - £600,000`) is 100% unexplained (`£96,000 > £50,000` limit). Accuracy never overrides unexplained risk-output drift.

## Key for `exam4_b`

1. **Quantitative checks:**
   - Total drift = `£280,000 - £320,000 = -£40,000`.
   - Unexplained residual = `|-£40,000 - (-£22,000)| = £18,000 <= £25,000` limit -> **PASSES** drift gate!
   - Overall MAE `2.1 < 2.8 bp` and turn MAE `3.6 <= 4.2 bp` -> **PASSES** accuracy and turn-regime gates!
2. **Blockers:** (a) Summing `flow_cell` across two distinct `projection_date` snapshots (`2026-09-30` and `2026-12-31`) double-counts overlapping 12-month windows (invalid aggregation axis); (b) `bob.validator` acting as both validator and promotion approver violates segregation of duties (`REJECTED_SEGREGATION`).
3. **Single governance fix:** Repair the cube query to group strictly by single `(origin_at, projection_date, risk_horizon, balance_policy, scenario_id, version_id)` and obtain independent promotion sign-off from a third accountable model owner (`carol.model_owner`), allowing `C2` to promote cleanly with zero parameter changes.

## Marked near-miss (74/100 — FAIL)
Candidate correctly calculates `-£184,000` and rejects `M2` on turn MAE, but on Change Card 4A approves `M2b` because both MAE and turn MAE beat `M1` — committing a critical failure by ignoring the £96,000 unexplained risk drift above the £50,000 escalation threshold.
