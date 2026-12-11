"""Evidence fingerprinting and integrity verification (SHA-256)."""
from __future__ import annotations
import hashlib
import json
import uuid
from datetime import datetime, timezone
from typing import Any


def sha256_hex(data: str | bytes) -> str:
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def canonicalize(obj: Any) -> str:
    """Deterministic JSON serialization for hashing."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def evidence_fingerprint(
    content: str,
    source_ref: str = "",
    evidence_type: str = "text",
    collected_at: str | None = None,
) -> dict[str, str]:
    """
    Produce a tamper-evident fingerprint for an evidence record.
    Returns content_hash (of body) and metadata_hash (of canonical metadata).
    """
    content_hash = sha256_hex(content.strip())
    meta = {
        "content_hash": content_hash,
        "source_ref": source_ref,
        "evidence_type": evidence_type,
        "collected_at": collected_at or datetime.now(timezone.utc).isoformat(),
    }
    metadata_hash = sha256_hex(canonicalize(meta))
    return {
        "content_hash": content_hash,
        "metadata_hash": metadata_hash,
        "algorithm": "sha256",
    }


def verify_content_hash(content: str, expected_hash: str) -> bool:
    return sha256_hex(content.strip()) == expected_hash.lower()


def new_id(prefix: str = "id") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:16]}"


def assessment_fingerprint(report: dict) -> str:
    """Hash a canonical assessment snapshot."""
    snapshot = {
        "investigation_id": report.get("investigation_id"),
        "summary": report.get("summary"),
        "confidence": report.get("confidence"),
        "claims": sorted(
            [{"id": c.get("id"), "text": c.get("text"), "confidence": c.get("confidence")}
             for c in report.get("claims", [])],
            key=lambda x: x.get("id") or "",
        ),
        "contradictions": sorted(
            [{"id": c.get("id"), "type": c.get("contradiction_type"), "explanation": c.get("explanation")}
             for c in report.get("contradictions", [])],
            key=lambda x: x.get("id") or "",
        ),
        "evidence_hashes": sorted(report.get("evidence_hashes", [])),
    }
    return sha256_hex(canonicalize(snapshot))


def make_evidence_bundle(
    investigation: dict,
    evidence_list: list[dict],
    claims: list[dict],
    contradictions: list[dict],
    assessment: dict | None,
    verifications: list[dict],
) -> dict:
    """Tamper-evident downloadable evidence bundle."""
    bundle = {
        "version": "1.0",
        "algorithm": "sha256",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "investigation": {
            "id": investigation.get("id"),
            "title": investigation.get("title"),
            "status": investigation.get("status"),
            "assessment_hash": investigation.get("assessment_hash"),
        },
        "evidence": [
            {
                "id": e.get("id"),
                "content_hash": e.get("content_hash"),
                "source_ref": e.get("source_ref"),
                "evidence_type": e.get("evidence_type"),
            }
            for e in evidence_list
        ],
        "claims": claims,
        "contradictions": contradictions,
        "assessment": assessment,
        "verifications": verifications,
    }
    bundle["bundle_hash"] = sha256_hex(canonicalize(bundle))
    return bundle
