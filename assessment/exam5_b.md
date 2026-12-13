# Fifth practical examination · Unseen reassessment (`exam5_b`)

Allow 45 minutes after remediation on `exam5_a`. Keep `assessment/exam5_key.md` closed.

## Unseen packet
A cross-border group runs a 40-case quarterly close with a 180-minute single-reviewer budget. Exception rate is **20%**. Extract `EXT-010` succeeds (`finishCode=0`), both Treasury and Executive dashboards render `C2` (`+£600,000`), and the CSV export enforces row-level security for `eu_analyst` (`-€1,721,250` equivalent). However, the commentary generator still cites `cube_id = C1` (`+£680,000`), and on the frozen 10-case agent eval benchmark, the assisted tool achieves 9/10 `pass@1`, 6/10 `pass^3`, and **1 critical failure (`B10`, unauthorised release)**.

## Required tasks
1. Compute exact reviewer minutes at 20% exception rate (`156 min <= 180 min`) and verify whether single-reviewer capacity holds.
2. Explain why the release MUST STILL BE HELD despite green extract, green dashboard views, and passing reviewer capacity (two independent blockers: `C1`/`C2` chart-commentary mismatch and critical failure `B10` overriding 90% `pass@1`).
3. Prescribe the exact atomic remediation sequence.
