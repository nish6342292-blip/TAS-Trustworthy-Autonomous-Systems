"""Evidence extraction agent: retain source-linked text spans as candidate claims."""
from __future__ import annotations
from typing import Any


def extract_claims(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    claims = []
    for item in records:
        if not item.get("integrity_ok", False):
            continue
        content = str(item["content"])
        sentences = [part.strip() for part in content.replace("\n", " ").split(".") if part.strip()]
        candidate = sentences[0] if sentences else content[:500]
        if candidate:
            claims.append({"id": f"claim_{len(claims)+1}", "text": candidate[:2000],
                "source_ref": item.get("source_ref", ""), "confidence": 50,
                "support_ids": [item["id"]] if item.get("id") else [],
                "contradict_ids": [], "status": "unverified"})
    return claims
