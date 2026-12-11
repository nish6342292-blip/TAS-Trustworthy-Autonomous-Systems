"""Seven-stage deterministic investigation orchestrator."""
from __future__ import annotations
from typing import Any
from backend.agents.collector import collect
from backend.agents.extractor import extract_claims
from backend.agents.reliability import assess
from backend.agents.assessment import build_assessment
from backend.agents.reporter import build_report
from backend.services.contradiction import detect_contradictions
from backend.services.verification import verify_assessment

AGENTS = ("investigation", "collector", "extractor", "contradiction",
          "reliability", "independent_verifier", "reporter")


def run_pipeline(title: str, description: str, evidence_records: list[dict[str, Any]]) -> dict[str, Any]:
    evidence = collect(evidence_records)
    claims = extract_claims(evidence)
    contradictions = [c.to_dict() for c in detect_contradictions(claims)]
    for cx in contradictions:
        if cx.get("claim_a_id") and cx.get("claim_b_id"):
            for claim in claims:
                if claim["id"] in (cx["claim_a_id"], cx["claim_b_id"]):
                    claim["contradict_ids"].append(cx.get("id", ""))
    reliability = assess(evidence, claims, contradictions)
    assessment = build_assessment(title, evidence, claims, contradictions, reliability)
    report = build_report(title, description, claims, contradictions, evidence, reliability, assessment)
    report["agents"] = [{"name": name, "status": "completed"} for name in AGENTS]
    report["independent_verification"] = verify_assessment(report)
    return report
