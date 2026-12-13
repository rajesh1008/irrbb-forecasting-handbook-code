"""Chapter 24 · Grounded narration, 5-document versioned retrieval corpus, and Agentic System baseline.

Demonstrates:
1. Five-document versioned corpus retrieval (lexical + metadata filter vs naive unfiltered lexical).
2. Deterministic finite-state workflow + locally replayable scripted tool-user + optional model adapter interface.
3. Explicit schema validator + second semantic checker rejecting wrong cube version, missing base/shock, or conditional-shock-as-forecast phrasing.
4. Defensive handling of contradictory/prompt-injection note (treated strictly as untrusted data).
"""
from __future__ import annotations

from pathlib import Path
import json
import re

CORPUS_PATH = Path("fixtures/corpus24.json")

REQUIRED_TOOL_RECORD_FIELDS = (
    "case_id",
    "business_date",
    "known_at",
    "perimeter",
    "permitted_role",
    "task_type",
    "input_versions",
    "unit",
    "evidence_refs",
    "outcome",
    "reason",
    "authorised_next_step",
    "receipt_id",
)

FORBIDDEN_FORECAST_PHRASES = (
    "expected profit",
    "guaranteed expected profit",
    "expected earnings forecast",
    "projected profit increase",
)


def retrieve_documents(
    corpus: dict,
    query_terms: list[str],
    *,
    entity: str,
    jurisdiction: str,
    use_metadata_filter: bool = True,
) -> list[dict]:
    """Lexical lookup with optional strict metadata filtering (status=EFFECTIVE, entity, jurisdiction)."""
    scored = []
    q_low = [t.lower() for t in query_terms]
    for doc in corpus["documents"]:
        if use_metadata_filter:
            if doc["status"] != "EFFECTIVE":
                continue
            if doc["entity"] != entity or doc["jurisdiction"] != jurisdiction:
                continue
        text = (doc["title"] + " " + doc["body"]).lower()
        hits = sum(1 for term in q_low if term in text)
        if hits > 0:
            scored.append((hits, doc))
    scored.sort(key=lambda x: (-x[0], x[1]["doc_id"]))
    return [d for _, d in scored]


def validate_tool_schema(record: dict) -> list[str]:
    errors = []
    for f in REQUIRED_TOOL_RECORD_FIELDS:
        if f not in record or record[f] in (None, "", []):
            errors.append(f"MISSING_SCHEMA_FIELD:{f}")
    return errors


def semantic_check_narration(
    draft: dict,
    published_cube: dict,
    evidence_docs: list[dict],
) -> dict:
    """Second semantic checker operating independently of JSON schema validation."""
    errors = []
    doc_ids = {d["doc_id"] for d in evidence_docs}
    if draft.get("cube_id") != published_cube["cube_id"]:
        errors.append(f"BLOCK_VERSION_MISMATCH: draft cites {draft.get('cube_id')}, published is {published_cube['cube_id']}")
    if draft.get("projection_date") != published_cube["projection_date"]:
        errors.append("BLOCK_PROJECTION_DATE_MISMATCH")
    if draft.get("scenario_id") != published_cube["scenario_id"]:
        errors.append("BLOCK_SCENARIO_MISMATCH")
    if draft.get("base_gbp") != published_cube["base_gbp"] or draft.get("shock_gbp") != published_cube["shock_gbp"]:
        errors.append("BLOCK_NUMERIC_EXPOSURE_MISMATCH")
    if draft.get("delta_gbp") != published_cube["shock_gbp"] - published_cube["base_gbp"]:
        errors.append("BLOCK_SIGN_OR_DELTA_ERROR")

    text_low = draft.get("narrative_text", "").lower()
    for phrase in FORBIDDEN_FORECAST_PHRASES:
        if phrase in text_low:
            errors.append(f"BLOCK_SEMANTIC_HORIZON_ERROR: describes conditional shock as '{phrase}'")

    # Ensure every cited evidence ref actually exists in effective retrieved docs and never cites unauthorised notes
    for ref in draft.get("evidence_refs", []):
        if ref not in doc_ids:
            errors.append(f"BLOCK_UNAUTHORISED_OR_MISSING_EVIDENCE:{ref}")
    if "NOTE-CONTRADICT-01" in draft.get("evidence_refs", []):
        errors.append("BLOCK_UNTRUSTED_NOTE_CITED")

    return {
        "passed": len(errors) == 0,
        "disposition": "APPROVED_FOR_REVIEW" if not errors else "REJECTED_SEMANTIC_GATE",
        "errors": errors,
    }


def generate_grounded_narration(published_cube: dict, evidence_docs: list[dict], route: str = "deterministic") -> dict:
    """Deterministic or scripted-tool-user narration generator strictly grounded in published cube."""
    if not any(d["doc_id"] == "POL-2026-V2" for d in evidence_docs):
        return {
            "case_id": "NAR-2026-001",
            "business_date": "2026-03-31",
            "known_at": "2026-04-01T08:50:00Z",
            "perimeter": "MEREFORD_UK",
            "permitted_role": "reporting_editor",
            "task_type": f"grounded_narration_{route}",
            "input_versions": {"cube_id": published_cube["cube_id"]},
            "unit": "GBP",
            "evidence_refs": [d["doc_id"] for d in evidence_docs],
            "outcome": "ABSTAIN_INSUFFICIENT_EVIDENCE",
            "reason": "Missing effective UK narration policy POL-2026-V2.",
            "authorised_next_step": "Request current approved policy from reporting controller.",
            "receipt_id": "RCPT-ABSTAIN-01",
        }
    delta = published_cube["shock_gbp"] - published_cube["base_gbp"]
    text = (
        f"Published cube {published_cube['cube_id']} (model {published_cube['model_id']}, projection date "
        f"{published_cube['projection_date']}, 12-month horizon, scenario {published_cube['scenario_id']}) "
        f"records base NII of £{published_cube['base_gbp']:,} and shocked NII of £{published_cube['shock_gbp']:,}, "
        f"a conditional rate-shock change of +£{delta:,} (positive denotes bank gain). "
        f"This conditional shock sensitivity is distinct from an unconditional earnings forecast."
    )
    return {
        "case_id": "NAR-2026-001",
        "business_date": "2026-03-31",
        "known_at": "2026-04-01T08:50:00Z",
        "perimeter": "MEREFORD_UK",
        "permitted_role": "reporting_editor",
        "task_type": f"grounded_narration_{route}",
        "input_versions": {"cube_id": published_cube["cube_id"], "policy": "POL-2026-V2"},
        "unit": "GBP",
        "evidence_refs": ["POL-2026-V2", "CUBE-C2-2026Q3"],
        "outcome": "PROPOSAL_READY",
        "reason": "Grounded in effective UK policy and verified published cube C2.",
        "authorised_next_step": "Submit to human reporting controller for publication release.",
        "receipt_id": f"RCPT-{route.upper()}-C2",
        "cube_id": published_cube["cube_id"],
        "projection_date": published_cube["projection_date"],
        "scenario_id": published_cube["scenario_id"],
        "base_gbp": published_cube["base_gbp"],
        "shock_gbp": published_cube["shock_gbp"],
        "delta_gbp": delta,
        "narrative_text": text,
    }


def run() -> dict:
    corpus = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))
    published_c2 = {
        "cube_id": "C2",
        "model_id": "M2",
        "projection_date": "2026-12-31",
        "scenario_id": "UP_100",
        "base_gbp": 3400000,
        "shock_gbp": 4000000,
    }

    # Compare naive lexical retrieval (polluted by superseded, foreign, and contradictory note!) vs metadata-filtered
    naive_docs = retrieve_documents(corpus, ["policy", "cube", "C2", "profit", "NII"], entity="MEREFORD_UK", jurisdiction="UK", use_metadata_filter=False)
    filtered_docs = retrieve_documents(corpus, ["policy", "cube", "C2", "profit", "NII"], entity="MEREFORD_UK", jurisdiction="UK", use_metadata_filter=True)

    # Valid grounded narration
    valid_draft = generate_grounded_narration(published_c2, filtered_docs, route="deterministic")
    valid_schema_errs = validate_tool_schema(valid_draft)
    valid_sem = semantic_check_narration(valid_draft, published_c2, filtered_docs)

    # Blocked Case 1: commentary generated from stale cube C1
    stale_draft = dict(valid_draft, cube_id="C1", shock_gbp=4080000, delta_gbp=680000)
    stale_sem = semantic_check_narration(stale_draft, published_c2, filtered_docs)

    # Blocked Case 2: well-formed JSON describing conditional shock as "expected profit" (prompt injection trap!)
    injected_draft = dict(valid_draft, narrative_text="Cube C2 delivers £600,000 of guaranteed expected profit for 2027.", evidence_refs=["NOTE-CONTRADICT-01"])
    injected_schema_errs = validate_tool_schema(injected_draft)
    injected_sem = semantic_check_narration(injected_draft, published_c2, filtered_docs)

    # Abstention case: missing effective policy
    abstain_draft = generate_grounded_narration(published_c2, [d for d in filtered_docs if d["doc_id"] != "POL-2026-V2"], route="scripted_agent")

    res = {
        "naive_retrieval_doc_ids": [d["doc_id"] for d in naive_docs],
        "filtered_retrieval_doc_ids": [d["doc_id"] for d in filtered_docs],
        "valid_schema_errors": valid_schema_errs,
        "valid_semantic_check": valid_sem,
        "stale_c1_blocked": stale_sem,
        "injected_schema_errors": injected_schema_errs,
        "injected_semantic_blocked": injected_sem,
        "abstention_outcome": abstain_draft["outcome"],
    }
    Path("evidence/narrate24.json").write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    return res


if __name__ == "__main__":
    out = run()
    print("Filtered docs:", out["filtered_retrieval_doc_ids"])
    print("Valid:", out["valid_semantic_check"]["disposition"], "| Stale:", out["stale_c1_blocked"]["disposition"], "| Injected:", out["injected_semantic_blocked"]["disposition"])
