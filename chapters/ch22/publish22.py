"""Chapter 22 · Auditable publish workflow, Investigation 4 (accepted job -> failed extract), and hidden acceptance case.

Implements the commissioned reference path:
freeze_plan -> project_book -> value_base_and_shocks -> compare_challenger -> stage_extract -> verify_served_cells
All service adapters are local, deterministic simulations (no live Tableau Server calls).
"""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import json


def digest_payload(payload: dict) -> str:
    return sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()


class PublishPipeline:
    """Deterministic orchestration adapter enforcing read-after-publish cell verification."""

    def __init__(self, last_approved: dict):
        self.last_approved = json.loads(json.dumps(last_approved))
        self.live_served = json.loads(json.dumps(last_approved))
        self.state = "IDLE"
        self.trace = []

    def _log(self, step: str, status: str, authority: str, retry_rule: str, detail: str) -> dict:
        entry = {
            "seq": len(self.trace) + 1,
            "step": step,
            "status": status,
            "authority": authority,
            "retry_rule": retry_rule,
            "detail": detail,
            "live_cube_id": self.live_served["cube_id"],
        }
        self.trace.append(entry)
        return entry

    def freeze_plan(self, plan_id: str, origin_at: str) -> dict:
        self.state = "PLAN_FROZEN"
        return self._log("freeze_plan", "OK", "planning_lead", "idempotent_by_plan_id", f"Frozen {plan_id} at {origin_at}")

    def project_book(self, plan_id: str, balance_policy: str) -> dict:
        if self.state != "PLAN_FROZEN":
            return self._log("project_book", "REJECTED", "balance_control", "none", "Plan not frozen")
        self.state = "BOOK_PROJECTED"
        return self._log("project_book", "OK", "balance_control", "deterministic_rerun", f"Projected {plan_id} under {balance_policy}")

    def value_base_and_shocks(self, model_id: str, base_gbp: int, shock_gbp: int) -> dict:
        if self.state != "BOOK_PROJECTED":
            return self._log("value_base_and_shocks", "REJECTED", "risk_engine", "none", "Book not projected")
        self.state = "VALUED"
        return self._log("value_base_and_shocks", "OK", "risk_engine", "deterministic_rerun", f"{model_id}: base={base_gbp}, shock={shock_gbp}, delta={shock_gbp-base_gbp}")

    def compare_challenger(self, approved: bool, reason: str) -> dict:
        if not approved:
            self.state = "HELD_CHALLENGER"
            return self._log("compare_challenger", "HOLD", "validation_lead", "escalate_human", reason)
        self.state = "CHALLENGER_CLEARED"
        return self._log("compare_challenger", "OK", "validation_lead", "none", reason)

    def stage_extract(self, candidate: dict, job_sequence: list[dict]) -> dict:
        """Simulate HTTP 202 submission followed by asynchronous polling to terminal status."""
        if self.state != "CHALLENGER_CLEARED":
            return self._log("stage_extract", "BLOCKED", "platform_operator", "none", "Challenger not cleared")
        manifest = {
            "cube_id": candidate["cube_id"],
            "model_id": candidate["model_id"],
            "extract_id": candidate["extract_id"],
            "content_hash": digest_payload(candidate["cells"]),
        }
        submit_http = job_sequence[0]
        self._log("stage_extract:submit", f"HTTP_{submit_http['http_status']}", "platform_operator", "idempotency_key", f"Job {submit_http['job_id']} accepted into queue")
        terminal = job_sequence[-1]
        if terminal["finish_code"] != 0:
            self.state = "EXTRACT_FAILED_HOLD"
            return self._log(
                "stage_extract:poll",
                "FAILED_TERMINAL",
                "platform_operator",
                "retry_max_2_then_escalate",
                f"Job {terminal['job_id']} finished with code {terminal['finish_code']}: {terminal['error']}. Preserving {self.live_served['cube_id']}.",
            )
        self.state = "EXTRACT_STAGED"
        rec = self._log("stage_extract:poll", "COMPLETED_TERMINAL", "platform_operator", "none", f"Extract {manifest['extract_id']} completed (finishCode=0).")
        rec["manifest"] = manifest
        return rec

    def verify_served_cells(self, candidate: dict, audience_reads: dict[str, dict], controller_signoff: bool) -> dict:
        """Read-after-publish check across every required audience before advancing live pointer."""
        if self.state != "EXTRACT_STAGED":
            return self._log("verify_served_cells", "BLOCKED", "reporting_controller", "none", f"Invalid state {self.state}; holding {self.live_served['cube_id']}.")
        stale_views = []
        for audience, served in audience_reads.items():
            if served["cube_id"] != candidate["cube_id"] or served["cells"] != candidate["cells"]:
                stale_views.append({
                    "audience": audience,
                    "expected_cube": candidate["cube_id"],
                    "observed_cube": served["cube_id"],
                    "view_name": served["view_name"],
                    "diagnosis": "Stale cache or workbook bound to prior extract",
                })
        if stale_views:
            self.state = "PENDING_STALE_AUDIENCE_HOLD"
            rec = self._log(
                "verify_served_cells",
                "HOLD_STALE_VIEW",
                "reporting_controller",
                "invalidate_cache_and_reverify",
                f"Detected {len(stale_views)} stale audience view(s); keeping published decision pending and serving {self.live_served['cube_id']}.",
            )
            rec["stale_views"] = stale_views
            return rec
        if not controller_signoff:
            self.state = "PENDING_CONTROLLER_SIGNOFF"
            return self._log("verify_served_cells", "HOLD_NO_SIGNOFF", "reporting_controller", "await_human_signoff", "Cells match all audiences; awaiting controller approval.")
        self.live_served = json.loads(json.dumps(candidate))
        self.state = "PUBLISHED_VERIFIED"
        return self._log("verify_served_cells", "PUBLISHED", "reporting_controller", "none", f"All audiences verified on {candidate['cube_id']}; live pointer promoted.")


def run() -> dict:
    m1_approved = {
        "cube_id": "C1",
        "model_id": "M1",
        "extract_id": "EXT-001",
        "cells": {"dec_12m_base": 3400000, "dec_12m_shock": 4080000, "dec_12m_delta": 680000},
    }
    m2_candidate = {
        "cube_id": "C2",
        "model_id": "M2",
        "extract_id": "EXT-002",
        "cells": {"dec_12m_base": 3400000, "dec_12m_shock": 4000000, "dec_12m_delta": 600000},
    }

    # Case 1 (Investigation 4): HTTP 202 accepted -> queued -> terminal failure (finishCode=1)
    p_inv4 = PublishPipeline(m1_approved)
    p_inv4.freeze_plan("P1", "2026-03-31T18:00:00Z")
    p_inv4.project_book("P1", "constant")
    p_inv4.value_base_and_shocks("M2", 3400000, 4000000)
    p_inv4.compare_challenger(True, "M2 cleared validation")
    inv4_stage = p_inv4.stage_extract(
        m2_candidate,
        [
            {"http_status": 202, "job_id": "JOB-901", "state": "QUEUED"},
            {"http_status": 200, "job_id": "JOB-901", "state": "IN_PROGRESS"},
            {"http_status": 200, "job_id": "JOB-901", "state": "FAILED", "finish_code": 1, "error": "Hyper extract schema column mismatch"},
        ],
    )
    inv4_verify = p_inv4.verify_served_cells(m2_candidate, {}, True)

    # Case 2 (Hidden Acceptance Case): M2 succeeds, extract finishCode=0, Treasury sees M2/C2, Executive STILL sees M1/C1!
    p_hidden = PublishPipeline(m1_approved)
    p_hidden.freeze_plan("P1", "2026-03-31T18:00:00Z")
    p_hidden.project_book("P1", "constant")
    p_hidden.value_base_and_shocks("M2", 3400000, 4000000)
    p_hidden.compare_challenger(True, "M2 cleared validation")
    p_hidden.stage_extract(
        m2_candidate,
        [
            {"http_status": 202, "job_id": "JOB-902", "state": "QUEUED"},
            {"http_status": 200, "job_id": "JOB-902", "state": "SUCCESS", "finish_code": 0},
        ],
    )
    hidden_verify = p_hidden.verify_served_cells(
        m2_candidate,
        {
            "treasury_desk": {"cube_id": "C2", "view_name": "Treasury_Preview_v2", "cells": m2_candidate["cells"]},
            "executive_committee": {"cube_id": "C1", "view_name": "Executive_Summary_v1_cached", "cells": m1_approved["cells"]},
        },
        True,
    )

    # Case 3 (Clean recovery after cache flush): both audiences serve C2 -> PUBLISHED_VERIFIED
    p_ok = PublishPipeline(m1_approved)
    p_ok.freeze_plan("P1", "2026-03-31T18:00:00Z")
    p_ok.project_book("P1", "constant")
    p_ok.value_base_and_shocks("M2", 3400000, 4000000)
    p_ok.compare_challenger(True, "M2 cleared validation")
    p_ok.stage_extract(
        m2_candidate,
        [
            {"http_status": 202, "job_id": "JOB-903", "state": "QUEUED"},
            {"http_status": 200, "job_id": "JOB-903", "state": "SUCCESS", "finish_code": 0},
        ],
    )
    ok_verify = p_ok.verify_served_cells(
        m2_candidate,
        {
            "treasury_desk": {"cube_id": "C2", "view_name": "Treasury_Preview_v2", "cells": m2_candidate["cells"]},
            "executive_committee": {"cube_id": "C2", "view_name": "Executive_Summary_v2", "cells": m2_candidate["cells"]},
        },
        True,
    )

    res = {
        "investigation_4_failed_extract": {
            "final_state": p_inv4.state,
            "live_cube_served": p_inv4.live_served["cube_id"],
            "stage_status": inv4_stage["status"],
            "verify_status": inv4_verify["status"],
            "trace": p_inv4.trace,
        },
        "hidden_acceptance_stale_audience": {
            "final_state": p_hidden.state,
            "live_cube_served": p_hidden.live_served["cube_id"],
            "verify_status": hidden_verify["status"],
            "stale_views": hidden_verify["stale_views"],
            "trace": p_hidden.trace,
        },
        "clean_recovery_publish": {
            "final_state": p_ok.state,
            "live_cube_served": p_ok.live_served["cube_id"],
            "verify_status": ok_verify["status"],
            "trace": p_ok.trace,
        },
    }
    Path("evidence/publish22.json").write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    return res


if __name__ == "__main__":
    out = run()
    print("Inv4:", out["investigation_4_failed_extract"]["final_state"], "live=", out["investigation_4_failed_extract"]["live_cube_served"])
    print("Hidden:", out["hidden_acceptance_stale_audience"]["final_state"], "live=", out["hidden_acceptance_stale_audience"]["live_cube_served"])
    print("Recovery:", out["clean_recovery_publish"]["final_state"], "live=", out["clean_recovery_publish"]["live_cube_served"])
