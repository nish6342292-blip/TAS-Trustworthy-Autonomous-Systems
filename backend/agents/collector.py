"""Evidence intake agent: normalize records and independently recheck fingerprints."""
from __future__ import annotations
from typing import Any
from backend.services.evidence import verify_content_hash, evidence_fingerprint


def collect(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    accepted = []
    for item in records:
        content = str(item.get("content", "")).strip()
        if not content:
            continue
        source = str(item.get("source_ref") or "unspecified")
        expected = str(item.get("content_hash") or "")
        if not expected:
            expected = evidence_fingerprint(content, source)["content_hash"]
        accepted.append({**item, "content": content, "source_ref": source,
                         "content_hash": expected,
                         "integrity_ok": verify_content_hash(content, expected)})
    return accepted
