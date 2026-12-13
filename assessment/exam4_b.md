# Fourth practical examination · Unseen reassessment (`exam4_b`)

Allow 50 minutes after remediation on `exam4_a`. Keep `assessment/exam4_key.md` closed.

## Unseen packet

A regional bank (`Ashford Retail`) holds £50m of floating mortgages (+100 bp immediate reset) funded by £40m of retail savings. Champion `C1` uses beta **45%** (producing `ΔNII = +£500,000 - £180,000 = +£320,000`), calm MAE **2.8 bp**, turn MAE **3.8 bp**. The governance drift limit is **£25,000** unexplained ΔNII and max turn MAE **4.2 bp**.

Challenger `C2` reports overall MAE **2.1 bp**, turn MAE **3.6 bp**, and beta **55%** (`ΔNII = +£280,000`, `-£40,000` drift vs `C1`). The developer submits a partial attribution memo explaining **-£22,000** from a documented promotional rate floor removal, leaving **-£18,000** unexplained. However, the result cube export mixes two `projection_date` snapshots (`2026-09-30` and `2026-12-31`) into a single `SUM(amount_minor)` total, and the validator (`bob.validator`) also acted as the promotion approver.

## Required tasks

1. Compute the exact total drift (`-£40,000`), explained drift (`-£22,000`), and unexplained residual (`£18,000`), and determine whether `C2` passes the quantitative accuracy, turn-regime, and unexplained-drift gates.
2. Identify both non-statistical blockers (overlapping snapshot aggregation in the cube; segregation-of-duties breach between validator and approver) and issue the exact disposition.
3. Explain what single change in governance evidence would allow `C2` to be promoted cleanly without altering a single model parameter.
