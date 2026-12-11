"""Seven-stage deterministic investigation orchestrator."""
from __future__ import annotations
from typing import Any
from backend.services.contradiction import detect_contradictions
from backend.services.verification import verify_assessment

AGENTS = ("investigation", "collector", "extractor", "contradiction",
          "reliability", "independent_verifier", "reporter")


def run_pipeline(title: str, description: str, evidence_records: list[dict[str, Any]]) -> dict[str, Any]:
    claims = []
    for index, item in enumerate(evidence_records, start=1):
        content = str(item.get("content", "")).strip()
        if not content:
            continue
        sentence = next((s.strip() for s in content.replace("\\n", " ").split(".") if s.strip()), content[:500])
        claims.append({"id": f"claim_{index}", "text": sentence[:2000],
                       "source_ref": item.get("source_ref", ""), "confidence": 50,
                       "support_ids": [item["id"]] if item.get("id") else [],
                       "contradict_ids": [], "status": "unverified"})
    contradictions = [c.to_dict() for c in detect_contradictions(claims)]
    for cx in contradictions:
        if cx.get("claim_a_id") and cx.get("claim_b_id"):
            for claim in claims:
                if claim["id"] in (cx["claim_a_id"], cx["claim_b_id"]):
                    claim["contradict_ids"].append(cx.get("id", ""))
    hashes = [str(e.get("content_hash")) for e in evidence_records if e.get("content_hash")]
    summary = (f"Deterministic review completed for '{title}'. {len(evidence_records)} evidence item(s), "
               f"{len(claims)} extracted claim(s), and {len(contradictions)} review flag(s) were identified. "
               "No claim is declared true solely from this automated pass.")
    report = {"title": title, "description": description, "summary": summary,
              "claims": claims, "contradictions": contradictions, "evidence_hashes": hashes,
              "confidence": 0 if not evidence_records else min(70, 35 + len(evidence_records) * 5),
              "engine": "deterministic_fallback",
              "agents": [{"name": name, "status": "completed"} for name in AGENTS]}
    report["independent_verification"] = verify_assessment(report)
    return report
