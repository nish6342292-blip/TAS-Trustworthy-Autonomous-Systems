from typing import Any

from backend.agents.research_agent import research_agent
from backend.agents.evidence_agent import evidence_agent
from backend.agents.contradiction_agent import contradiction_agent
from backend.agents.verification_agent import verification_agent


class TASOrchestrator:
    """Coordinates the four core TAS intelligence agents."""

    def __init__(self):
        self.name = "TAS Multi-Agent Orchestrator"

    async def run_research(self, question: str) -> dict[str, Any]:
        return await research_agent.investigate(question)

    async def register_evidence(
        self,
        investigation_id: str,
        claim: str,
        source_url: str,
        source_text: str
    ) -> dict[str, Any]:
        return await evidence_agent.register_evidence(
            investigation_id,
            claim,
            source_url,
            source_text
        )

    async def compare_claims(
        self,
        claim_a: str,
        claim_b: str
    ) -> dict[str, Any]:
        return await contradiction_agent.compare_claims(
            claim_a,
            claim_b
        )

    async def fingerprint_evidence(
        self,
        evidence: dict[str, Any]
    ) -> dict[str, Any]:
        return await verification_agent.verify_evidence(evidence)

    def get_status(self) -> dict[str, Any]:
        return {
            "project": "TAS",
            "orchestrator": self.name,
            "status": "operational",
            "agents": {
                "research": research_agent.status,
                "evidence": evidence_agent.status,
                "contradiction": contradiction_agent.status,
                "verification": verification_agent.status
            }
        }


tas_orchestrator = TASOrchestrator()
