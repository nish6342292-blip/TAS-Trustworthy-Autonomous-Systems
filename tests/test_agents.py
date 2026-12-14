import pytest

from backend.agents.evidence_agent import evidence_agent
from backend.agents.contradiction_agent import contradiction_agent
from backend.agents.verification_agent import verification_agent
from backend.agents.orchestrator import tas_orchestrator


@pytest.mark.asyncio
async def test_evidence_registration():
    result = await evidence_agent.register_evidence(
        investigation_id="TEST-001",
        claim="Blockchain can provide tamper-evident records.",
        source_url="https://example.com/research",
        source_text="Blockchain uses cryptographic hashes."
    )
    assert result["status"] == "registered"
    assert result["reliability"] == "unassessed"


@pytest.mark.asyncio
async def test_contradiction_review():
    result = await contradiction_agent.compare_claims(
        "Blockchain improves transparency.",
        "Blockchain does not improve transparency."
    )
    assert result["status"] == "completed"
    assert result["comparison"] == "requires_review"
    assert result["potential_signal"] == "opposite_polarity_overlap"
    assert "transparency" in result["shared_terms"]
    assert result["analysis_method"] == "deterministic_lexical_screen"
    assert result["verified_contradiction"] is False


@pytest.mark.asyncio
async def test_evidence_fingerprint():
    result = await verification_agent.verify_evidence({
        "evidence_id": "TEST-EVD-001",
        "claim": "Test evidence",
        "source_url": "https://example.com"
    })
    assert result["status"] == "fingerprinted"
    assert len(result["fingerprint"]) == 64
    assert result["algorithm"] == "SHA-256"


def test_orchestrator_status():
    result = tas_orchestrator.get_status()
    assert result["status"] == "operational"
    assert all(
        status == "ready"
        for status in result["agents"].values()
    )


@pytest.mark.asyncio
async def test_contradiction_numeric_disagreement_is_only_a_review_signal():
    result = await contradiction_agent.compare_claims(
        "The system processed 120 requests.",
        "The system processed 180 requests."
    )
    assert result["comparison"] == "requires_review"
    assert result["potential_signal"] == "numeric_disagreement"
    assert result["verified_contradiction"] is False


@pytest.mark.asyncio
async def test_contradiction_requires_both_claims():
    with pytest.raises(ValueError):
        await contradiction_agent.compare_claims("A claim with enough text", "")
