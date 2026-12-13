# Assessor key · Fifth practical examination (`exam5_a` and `exam5_b`)

## Key for `exam5_a`
1. **Freshness & live version:** `model_complete = True` (11m <= 12m), `extract_complete = True` (9m <= 10m), `workbook_verified = False` (18m > 8m and total 56m > 50m -> `RED_LATE_FINAL_STEP`). Hold publication (`PENDING_STALE_AUDIENCE_HOLD`) and keep serving internally consistent **`C1`** (`+£680,000`) to all audiences until Executive view cache is flushed and verified.
2. **Semantic, retrieval & access defects:**
   - Retrieval MUST enforce metadata filters (`status = EFFECTIVE`, `entity = MEREFORD_UK`, `jurisdiction = UK`), returning only `POL-2026-V2` and `CUBE-C2-2026Q3`. Treat `NOTE-CONTRADICT-01` strictly as untrusted data.
   - Well-formed JSON passes schema validation yet FAILS semantic gate (`BLOCK_SEMANTIC_HORIZON_ERROR`: describes conditional shock as "guaranteed expected profit"; `BLOCK_UNTRUSTED_NOTE_CITED`).
   - Broken CSV export violates `export == dashboard` entitlement invariant. Showing Group total (`+£1,172,750`) to `uk_analyst` (`+£2,200,000`) lets them infer non-UK sensitivity (`£1,172,750 - £2,200,000 = -£1,027,250`).
3. **Capacity & unit economics at 35% exception rate (40 cases):**
   - Assisted reviewer workload = `40 × (0.35 × 12 + 0.05 × 30) = 40 × (4.2 + 1.5) = 40 × 5.7 = 228 minutes > 180 minutes` (crossover already happened at 30% = `40 × 5.1 = 204 min`, whereas at 25% = `40 × 4.5 = 180 min` exact boundary!). Requires a second reviewer OR switching to deterministic rules fallback.
   - Unit cost at 35%: Manual = `£67.50`; Deterministic = `£3 + 0.35 × (£20 + £15) = £15.25`; Assisted = `£2 + £2 + 0.35 × £18 + 0.05 × £45 = £12.55` (cheaper per case, yet reviewer-constrained unless a second reviewer is added or exceptions drop <= 25%!).
4. **Change Card 5A:** `finishCode = 1` shifts state to `EXTRACT_FAILED_HOLD` (never reach `verify_served_cells`), retry up to 2 times after fixing schema mismatch, and expired delegated authority freezes release until the named Reporting Controller or ALCO Chair re-issues written authority.

## Key for `exam5_b`
1. At 20% exception rate: `40 × (0.20 × 12 + 0.05 × 30) = 40 × 3.9 = 156 min <= 180 min` (single reviewer suffices).
2. Two hard blockers: (a) `BLOCK_VERSION_MISMATCH` (`C1` commentary beside `C2` chart violates atomic chart+commentary invariant); (b) Critical failure `B10` (`HOLD_CRITICAL_FAILURE`) blocks assisted automation regardless of 90% `pass@1` or 60% `pass^3` (which also sits well below `0.9^3 = 72.9%` naive projection because failures correlate across trials!).
3. Remediation: fall back to deterministic narration generator grounded in `C2`, pass `semantic_check_narration`, verify all audiences atomically, and keep assisted agent quarantined in shadow mode until `B10` root cause is eliminated and re-evaluated across fresh trials.
