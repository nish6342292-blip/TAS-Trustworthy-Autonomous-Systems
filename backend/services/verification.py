"""Independent verification helpers with explicit uncertainty."""
from __future__ import annotations
from typing import Any


def verify_assessment(report: dict[str, Any]) -> dict[str, Any]:
    """Challenge an assessment using structural checks independent of its summary."""
    claims = report.get("claims") or []
    contradictions = report.get("contradictions") or []
    evidence_hashes = report.get("evidence_hashes") or []
    unsupported = [c.get("id") for c in claims if not c.get("support_ids")]
    unresolved = [c.get("id") for c in contradictions if c.get("status", "open") == "open"]
    issues = []
    if not evidence_hashes:
        issues.append("No evidence fingerprints are attached to the assessment.")
    if unsupported:
        issues.append(f"{len(unsupported)} claim(s) have no linked supporting evidence.")
    if unresolved:
        issues.append(f"{len(unresolved)} contradiction(s) remain unresolved.")
    return {
        "verdict": "needs_review" if issues else "structurally_supported",
        "independent": True,
        "checks": {"evidence_present": bool(evidence_hashes),
                   "claims_have_support": not unsupported,
                   "contradictions_resolved": not unresolved},
        "unsupported_claim_ids": unsupported,
        "unresolved_contradiction_ids": unresolved,
        "issues": issues,
        "disclaimer": "Structural checks do not establish the truth of underlying claims.",
    }
