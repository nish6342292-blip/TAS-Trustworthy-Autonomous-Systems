"""Reliability agent: conservative evidence coverage indicators, not truth scores."""
from __future__ import annotations
from typing import Any


def assess(evidence: list[dict[str, Any]], claims: list[dict[str, Any]], contradictions: list[dict[str, Any]]) -> dict[str, Any]:
    valid = [e for e in evidence if e.get("integrity_ok")]
    sources = {e.get("source_ref") for e in valid if e.get("source_ref") not in (None, "", "unspecified")}
    unsupported = sum(1 for c in claims if not c.get("support_ids"))
    unresolved = sum(1 for c in contradictions if c.get("contradiction_type") not in ("duplicate",))
    coverage = 0 if not claims else round(100 * (len(claims) - unsupported) / len(claims))
    return {"evidence_integrity_rate": 100 if not evidence else round(100 * len(valid) / len(evidence)),
            "distinct_source_count": len(sources), "claim_support_coverage": coverage,
            "unresolved_flag_count": unresolved,
            "method": "transparent_coverage_heuristic",
            "warning": "Coverage indicators measure traceability, not factual accuracy."}
