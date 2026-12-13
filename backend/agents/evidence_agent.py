from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse


class EvidenceAgent:
    """
    TAS Evidence Agent.
    Validates and structures evidence submitted to an investigation.
    """

    def __init__(self):
        self.name = "TAS Evidence Agent"
        self.status = "ready"

    async def register_evidence(
        self,
        investigation_id: str,
        claim: str,
        source_url: str,
        source_text: str
    ) -> dict[str, Any]:

        investigation_id = investigation_id.strip()
        claim = claim.strip()
        source_url = source_url.strip()
        source_text = source_text.strip()

        if not investigation_id or not claim or not source_text:
            raise ValueError(
                "Investigation ID, claim, and source text are required."
            )

        parsed_url = urlparse(source_url)

        if parsed_url.scheme not in ("http", "https") or not parsed_url.netloc:
            raise ValueError("A valid HTTP or HTTPS source URL is required.")

        return {
            "agent": self.name,
            "status": "registered",
            "evidence_id": f"EVD-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S%f')}",
            "investigation_id": investigation_id,
            "claim": claim,
            "source_url": source_url,
            "source_text": source_text,
            "reliability": "unassessed",
            "created_at": datetime.now(timezone.utc).isoformat()
        }


evidence_agent = EvidenceAgent()
