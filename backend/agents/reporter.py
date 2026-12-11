"""Reporter agent: produce a provenance-first, judge-readable result bundle."""
from __future__ import annotations
from typing import Any


def build_report(title: str, description: str, claims: list[dict[str, Any]],
                 contradictions: list[dict[str, Any]], evidence: list[dict[str, Any]],
                 reliability: dict[str, Any], assessment: dict[str, Any]) -> dict[str, Any]:
    return {"title": title, "description": description, **assessment,
            "claims": claims, "contradictions": contradictions,
            "evidence_hashes": [e.get("content_hash") for e in evidence if e.get("content_hash")],
            "reliability": reliability, "engine": "deterministic_fallback"}
