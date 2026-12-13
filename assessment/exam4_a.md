# Fourth practical examination · The disputed risk drop (`exam4_a`)

Allow 60 minutes with paper, calculator, SQLite or standard-library Python. Hand in your first disposition sheet before opening the change card. Do not open `assessment/exam4_key.md`, `refresh19.py`, `cube20.py` or `compare18.py` before submitting.

## Learner packet

After completing Chapters 16–20, you are called into an emergency review of Mereford UK Bank's Q3 2026 forecast release. Two committees are arguing over why reported 12-month ΔNII (+100 bp) on a £100m floating-loan / £80m retail-savings book dropped from **+£600,000** (Champion `M1`, deposit beta 50%, origin `2026-03-31T18:00:00Z`, runoff policy) to **+£416,000** in a newly staged table labelled "Q3 Challenger Cube".

You are given four incomplete or conflicting artefacts:
1. **Model scorecard:** Challenger `M2` achieves an overall mean absolute error (MAE) of **2.60 bp** across ten historical months versus Champion `M1`'s **3.20 bp**. However, the last two months of the test window were a rate-reversal regime where `M2` suffered errors of **9.0 bp and 9.0 bp**, whereas `M1` suffered **4.0 bp and 4.0 bp**.
2. **Cube export extract:** The Q3 table contains two rows for `MORTGAGE` and `SAVINGS` summing to **+£416,000** (`+£1,000,000` loan gain less `-£584,000` deposit cost at beta 73%), but the `balance_policy` column is blank and the `origin_at` column shows `2026-06-30T18:00:00Z` attached to header `C20-MAR-RUN` (`2026-03-31T18:00:00Z`).
3. **Developer sign-off note:** Signed solely by `alice.modeller`, who is both the model developer and the person who clicked "Approved for staging". No attribution memo explains the `-£184,000` ΔNII drift relative to `M1`.
4. **Consultant regulatory memo:** Claims the bank must immediately promote `M2` because the 9 November 2026 BCBS additional Pillar 2 guidance consultation requires lower average deposit-beta MAE.

## Required tasks

1. Formulate at least two competing hypotheses separating the **model recalibration effect** (`50% -> 73%` beta) from **cube integrity / policy / origin defects**.
2. Design a discriminating rerun on a matched single-origin, single-policy cube and quantify the exact residual attributable to the unexplained beta jump (`-£184,000`).
3. Audit every governance, statistical, relational-schema, and regulatory defect in the four artefacts (turn-regime gate, unexplained drift gate, segregation of duties, mixed-origin foreign key violation, blank `balance_policy`, and non-effective consultation status).
4. Issue a formal hold or promotion disposition, prove how you recreate the exact Champion `M1` baseline bit-for-bit after rejecting `M2`, and state the exact evidence required before any future challenger can be promoted.

### Change card 4A (withhold until first sheet is collected)

Operations corrects the cube export: the `origin_at` mismatch is repaired and `balance_policy` is restored to `runoff`, AND a revised candidate `M2b` is submitted with calm MAE **2.0 bp**, turn MAE **3.0 bp** (beating `M1` on BOTH mean and rate turn!), independent validation by `bob.validator`, and ΔNII **+£504,000** (beta 62%, `-£96,000` drift vs `M1`), still with **no attribution memo**. Does your promotion disposition reverse? Quantify the unexplained residual against the **£50,000** drift limit and defend your decision.
