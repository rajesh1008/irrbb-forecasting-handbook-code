"""Chapter 27 · Disrupted reporting day, atomic chart+commentary rollback drill, and SR 26-2 / NIST governance."""
from __future__ import annotations

from pathlib import Path
import json


class AtomicReleaseBoard:
    """Enforces atomic swap of chart and commentary so mixed versions can never be served."""

    def __init__(self, chart_v: str, comm_v: str, as_of: str):
        self.live = {"chart_version": chart_v, "commentary_version": comm_v, "as_of": as_of, "consistent": chart_v == comm_v}
        self.staged_commentary = None
        self.staged_chart = None
        self.log = []

    def stage_commentary(self, version: str):
        self.staged_commentary = version
        self.log.append({"event": "STAGE_COMMENTARY", "version": version, "live": dict(self.live)})

    def stage_chart_refresh(self, version: str, succeeded: bool):
        if not succeeded:
            # Refresh failed after commentary was staged -> discard staged commentary and hold consistent live version!
            self.staged_commentary = None
            self.staged_chart = None
            self.log.append({"event": "REFRESH_FAILED_ROLLBACK", "failed_version": version, "live_preserved": dict(self.live)})
            return False
        self.staged_chart = version
        self.log.append({"event": "STAGE_CHART_OK", "version": version, "live": dict(self.live)})
        return True

    def commit_atomic(self, as_of: str) -> bool:
        if not self.staged_chart or not self.staged_commentary or self.staged_chart != self.staged_commentary:
            self.log.append({"event": "COMMIT_BLOCKED_INCONSISTENT", "live_preserved": dict(self.live)})
            return False
        self.live = {"chart_version": self.staged_chart, "commentary_version": self.staged_commentary, "as_of": as_of, "consistent": True}
        self.staged_chart = None
        self.staged_commentary = None
        self.log.append({"event": "ATOMIC_COMMIT_OK", "live": dict(self.live)})
        return True


def run() -> dict:
    board = AtomicReleaseBoard("C1", "C1", "2026-03-31")
    # Disrupted day: commentary C2 staged first, then Tableau extract refresh fails!
    board.stage_commentary("C2")
    failed = board.stage_chart_refresh("C2", succeeded=False)
    blocked = board.commit_atomic("2026-04-01")
    after_failure_live = dict(board.live)

    # Recovery drill: both chart and commentary staged cleanly for C2 and swapped atomically!
    board.stage_commentary("C2")
    ok_chart = board.stage_chart_refresh("C2", succeeded=True)
    committed = board.commit_atomic("2026-04-01")
    after_recovery_live = dict(board.live)

    res = {
        "refresh_failed": not failed,
        "partial_commit_blocked": not blocked,
        "after_failure_live": after_failure_live,
        "recovery_committed": ok_chart and committed,
        "after_recovery_live": after_recovery_live,
        "governance_scope_matrix": {
            "quantitative_irrbb_engine": "In scope of US interagency SR 26-2 (April 2026) Model Risk Management guidance where applicable.",
            "generative_or_agentic_narration_assistant": "Explicitly excluded from SR 26-2 per p. 3 footnote 3; governed separately via deterministic semantic gates, human review, and voluntary NIST AI RMF GenAI Profile controls.",
            "tableau_publish_workflow": "Governed via operational IT change control, atomic version gates, and BCBS 239 reporting reconciliation.",
        },
        "trace": board.log,
    }
    Path("evidence/rollback27.json").write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    return res


if __name__ == "__main__":
    out = run()
    print("After failure:", out["after_failure_live"], "| After recovery:", out["after_recovery_live"])
