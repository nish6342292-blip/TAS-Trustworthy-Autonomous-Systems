import hashlib
import json
from datetime import datetime, timezone
from typing import Any


class VerificationAgent:
    """
    TAS Verification Agent.
    Generates SHA-256 fingerprints for evidence records.
    """

    def __init__(self):
        self.name = "TAS Verification Agent"
        self.status = "ready"

    async def verify_evidence(
        self,
        evidence: dict[str, Any]
    ) -> dict[str, Any]:

        if not isinstance(evidence, dict) or not evidence:
            raise ValueError("A non-empty evidence record is required.")

        canonical_data = json.dumps(
            evidence,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False
        )

        fingerprint = hashlib.sha256(
            canonical_data.encode("utf-8")
        ).hexdigest()

        return {
            "agent": self.name,
            "status": "fingerprinted",
            "algorithm": "SHA-256",
            "fingerprint": fingerprint,
            "verified": False,
            "verification_note": (
                "Fingerprint generated. This proves record integrity "
                "only when compared against a trusted stored fingerprint."
            ),
            "created_at": datetime.now(timezone.utc).isoformat()
        }


verification_agent = VerificationAgent()
