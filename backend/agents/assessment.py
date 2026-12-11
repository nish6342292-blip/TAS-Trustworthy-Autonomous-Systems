"""Assessment agent: compose a bounded, uncertainty-aware assessment."""
from __future__ import annotations
from typing import Any


def build_assessment(title: str, evidence: list[dict[str, Any]], claims: list[dict[str, Any]],
                     contradictions: list[dict[str, Any]], reliability: dict[str, Any]) -> dict[str, Any]:
    summary = (f"Assessment for '{title}': {len(evidence)} evidence item(s), {len(claims)} "
               f"candidate claim(s), and {len(contradictions)} review flag(s). "
               "The pipeline preserves disagreement and does not determine truth.")
    confidence = min(70, 30 + 5 * len(evidence)) if evidence else 0
    if reliability.get("evidence_integrity_rate", 0) < 100:
        confidence = min(confidence, 25)
    if contradictions:
        confidence = min(confidence, 55)
    return {"summary": summary, "confidence": confidence}
