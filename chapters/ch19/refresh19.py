"""Chapter 19 · Model refresh lifecycle, Investigation 5 (rate-turn failure & unexplained drift), and rollback.

Exact rational arithmetic, finite-state train -> validate -> stage -> promote/rollback workflow,
independent sign-off enforcement, and bit-for-bit champion restoration verification.
"""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
import json

FIXTURE_PATH = Path("fixtures/refresh19.json")


def canonical_digest(obj: dict) -> str:
    return sha256(json.dumps(obj, sort_keys=True, default=str).encode("utf-8")).hexdigest()


def score_candidate(cand: dict, champ: dict, limits: dict) -> dict:
    """Compute exact MAE, turn-regime MAE, risk drift, and unexplained residual."""
    calm = [F(x) for x in cand["calm_errors_bp"]]
    turn = [F(x) for x in cand["turn_errors_bp"]]
    all_errs = calm + turn
    overall_mae = sum(all_errs) / len(all_errs)
    calm_mae = sum(calm) / len(calm)
    turn_mae = sum(turn) / len(turn)

    dnii_drift = F(cand["dnii_gbp"]) - F(champ["dnii_gbp"])
    deve_drift = F(cand["deve_gbp"]) - F(champ["deve_gbp"])
    explained = F(cand.get("explained_drift_gbp", 0))
    unexplained_dnii = abs(dnii_drift - explained)

    # Independent check of ΔNII from beta on the 100m loan / 80m deposit book (+100 bp)
    oracle_dnii = F(100000000, 100) - F(80000000 * cand["beta_pct"], 10000)
    if oracle_dnii != F(cand["dnii_gbp"]):
        raise ValueError(f"ΔNII mismatch for {cand['model_id']}: expected {oracle_dnii}, got {cand['dnii_gbp']}")

    max_overall = F(limits["max_overall_mae_bp"])
    max_turn = F(limits["max_turn_mae_bp"])
    max_unexp_dnii = F(limits["max_unexplained_dnii_drift_gbp"])
    max_unexp_deve = F(limits["max_unexplained_deve_drift_gbp"])

    reasons = []
    if overall_mae > max_overall:
        reasons.append(f"OVERALL_MAE_EXCEEDED ({float(overall_mae):.2f} > {float(max_overall):.2f} bp)")
    if turn_mae > max_turn:
        reasons.append(f"TURN_REGIME_MAE_EXCEEDED ({float(turn_mae):.2f} > {float(max_turn):.2f} bp)")
    if unexplained_dnii > max_unexp_dnii:
        reasons.append(f"UNEXPLAINED_DNII_DRIFT ({int(unexplained_dnii)} > {int(max_unexp_dnii)} GBP)")
    if abs(deve_drift) > max_unexp_deve and not cand.get("attribution_memo", "").strip():
        reasons.append(f"UNEXPLAINED_DEVE_DRIFT ({int(abs(deve_drift))} > {int(max_unexp_deve)} GBP)")

    return {
        "model_id": cand["model_id"],
        "version": cand["version"],
        "overall_mae_bp": overall_mae,
        "calm_mae_bp": calm_mae,
        "turn_mae_bp": turn_mae,
        "dnii_gbp": F(cand["dnii_gbp"]),
        "deve_gbp": F(cand["deve_gbp"]),
        "dnii_drift_gbp": dnii_drift,
        "deve_drift_gbp": deve_drift,
        "unexplained_dnii_drift_gbp": unexplained_dnii,
        "beats_champion_mean": overall_mae < (sum(F(x) for x in champ["calm_errors_bp"] + champ["turn_errors_bp"]) / (len(champ["calm_errors_bp"]) + len(champ["turn_errors_bp"]))),
        "passes_turn_gate": turn_mae <= max_turn,
        "passes_drift_gate": unexplained_dnii <= max_unexp_dnii and (abs(deve_drift) <= max_unexp_deve or bool(cand.get("attribution_memo", "").strip())),
        "eligible_for_staging": len(reasons) == 0,
        "rejection_or_escalation_reasons": reasons,
        "model_digest": canonical_digest(cand),
    }


class RefreshRegistry:
    """Finite-state model registry enforcing train -> validate -> stage -> promote / rollback."""

    def __init__(self, champion: dict, limits: dict):
        self.limits = limits
        self.champion_snapshot = json.loads(json.dumps(champion))
        self.champion_digest = canonical_digest(self.champion_snapshot)
        self.active = json.loads(json.dumps(champion))
        self.staged = None
        self.history = []

    def _record(self, event: str, model_id: str, actor: str, status: str, detail: str) -> dict:
        rec = {
            "seq": len(self.history) + 1,
            "event": event,
            "model_id": model_id,
            "actor": actor,
            "status": status,
            "detail": detail,
            "active_model": self.active["model_id"],
            "active_digest": canonical_digest(self.active),
        }
        self.history.append(rec)
        return rec

    def train(self, cand: dict) -> dict:
        return self._record("TRAIN", cand["model_id"], cand["developer"], "TRAINED", f"Dataset {cand['training_dataset_id']}")

    def validate(self, cand: dict, validator: str) -> dict:
        if validator == cand["developer"]:
            return self._record("VALIDATE", cand["model_id"], validator, "REJECTED_INDEPENDENCE", "Developer cannot independently validate own model.")
        score = score_candidate(cand, self.active, self.limits)
        if score["eligible_for_staging"]:
            rec = self._record("VALIDATE", cand["model_id"], validator, "VALIDATED", "Passed accuracy, turn-regime, and risk-drift gates.")
        else:
            status = "ESCALATED_UNEXPLAINED_DRIFT" if not score["passes_drift_gate"] else "FAILED_TURN_GATE"
            rec = self._record("VALIDATE", cand["model_id"], validator, status, "; ".join(score["rejection_or_escalation_reasons"]))
        rec["score"] = score
        return rec

    def stage(self, cand: dict, operator: str, validation_rec: dict, force_staging: bool = False) -> dict:
        if validation_rec["status"] != "VALIDATED" and not force_staging:
            return self._record("STAGE", cand["model_id"], operator, "BLOCKED_UNVALIDATED", f"Cannot stage from status {validation_rec['status']}.")
        self.staged = json.loads(json.dumps(cand))
        return self._record("STAGE", cand["model_id"], operator, "STAGED", "Candidate staged in isolated shadow environment; production champion untouched.")

    def promote(self, approver: str, validation_rec: dict) -> dict:
        if self.staged is None:
            return self._record("PROMOTE", "NONE", approver, "BLOCKED_NO_STAGED", "No staged candidate exists.")
        if approver in (self.staged["developer"], validation_rec["actor"]):
            return self._record("PROMOTE", self.staged["model_id"], approver, "REJECTED_SEGREGATION", "Approver must be independent of developer and validator.")
        if validation_rec["status"] != "VALIDATED":
            return self._record("PROMOTE", self.staged["model_id"], approver, "BLOCKED_FAILED_VALIDATION", "Cannot promote candidate without VALIDATED receipt.")
        self.active = json.loads(json.dumps(self.staged))
        self.staged = None
        return self._record("PROMOTE", self.active["model_id"], approver, "PROMOTED", f"Promoted {self.active['model_id']} v{self.active['version']} with independent sign-off.")

    def rollback_staged(self, operator: str, reason: str) -> dict:
        removed = self.staged["model_id"] if self.staged else "NONE"
        self.staged = None
        self.active = json.loads(json.dumps(self.champion_snapshot))
        verified = canonical_digest(self.active) == self.champion_digest
        if not verified:
            raise AssertionError("Champion restoration digest mismatch!")
        return self._record("ROLLBACK", removed, operator, "ROLLED_BACK_VERIFIED", f"{reason}; restored champion {self.active['model_id']} with verified SHA-256 parity.")


def run() -> dict:
    d = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    champ = d["candidates"]["M1_champion"]
    limits = d["governance_limits"]

    scores = {k: score_candidate(v, champ, limits) for k, v in d["candidates"].items()}

    # Trace 1: Investigation 5 — M2 beats mean (2.6 vs 3.2) but fails turn (9.0) & drifts (-184,000 GBP)
    reg_fail = RefreshRegistry(champ, limits)
    m2 = d["candidates"]["M2_turn_fail_drift"]
    t1 = reg_fail.train(m2)
    v1 = reg_fail.validate(m2, m2["validator"])
    # Simulate forced staging in shadow, blocked promotion, and verified rollback restoring exact M1
    s1 = reg_fail.stage(m2, "ops.platform", v1, force_staging=True)
    p1 = reg_fail.promote(m2["approver"], v1)
    rb1 = reg_fail.rollback_staged("ops.platform", "Failed turn-regime and unexplained drift gates")

    # Trace 2: M2b beats mean (2.2) AND passes turn (3.0) yet fails unexplained drift (-96,000 GBP)
    reg_drift = RefreshRegistry(champ, limits)
    m2b = d["candidates"]["M2b_good_accuracy_unexplained_drift"]
    reg_drift.train(m2b)
    v2b = reg_drift.validate(m2b, m2b["validator"])
    s2b = reg_drift.stage(m2b, "ops.platform", v2b)

    # Trace 3: M3 passes all gates, independent validation & approval -> clean promotion
    reg_ok = RefreshRegistry(champ, limits)
    m3 = d["candidates"]["M3_controlled_challenger"]
    reg_ok.train(m3)
    v3_self = reg_ok.validate(m3, m3["developer"])  # segregation test
    v3 = reg_ok.validate(m3, m3["validator"])
    s3 = reg_ok.stage(m3, "ops.platform", v3)
    p3 = reg_ok.promote(m3["approver"], v3)

    results = {
        "fixture_id": d["id"],
        "champion_digest": canonical_digest(champ),
        "scores": scores,
        "investigation_5_turn_fail_rollback": {
            "trace": reg_fail.history,
            "restored_champion_matches_original_digest": canonical_digest(reg_fail.active) == canonical_digest(champ),
            "restored_dnii_gbp": reg_fail.active["dnii_gbp"],
        },
        "unexplained_drift_escalation_despite_accuracy": {
            "validation_status": v2b["status"],
            "staging_status": s2b["status"],
        },
        "controlled_promotion_trace": {
            "self_validation_blocked": v3_self["status"],
            "final_status": p3["status"],
            "active_model": reg_ok.active["model_id"],
            "trace": reg_ok.history,
        },
        "transfers": d["transfers"],
    }
    Path("evidence/refresh19.json").write_text(json.dumps(results, default=str, indent=2) + "\n", encoding="utf-8")
    return results


if __name__ == "__main__":
    r = run()
    for k, s in r["scores"].items():
        print(f"{k}: mae={float(s['overall_mae_bp']):.2f} turn={float(s['turn_mae_bp']):.2f} drift={int(s['dnii_drift_gbp']):+d} eligible={s['eligible_for_staging']}")
