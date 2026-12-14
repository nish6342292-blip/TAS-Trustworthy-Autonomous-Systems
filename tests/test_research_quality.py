import pytest

from backend.agents.research_agent import research_agent
from backend.services.research_quality import query_terms, score_relevance


def test_generic_search_terms_do_not_drive_relevance():
    assert query_terms("run for research") == set()


def test_specific_terms_are_extracted():
    assert query_terms("How does SHA-256 protect evidence integrity?") == {
        "sha", "256", "protect", "evidence", "integrity"
    }


def test_relevance_explains_matched_terms():
    result = score_relevance(
        "cryptographic evidence integrity",
        "Cryptographic evidence integrity standards",
        "",
        "",
        "https://www.nist.gov/example",
    )
    assert result["score"] > 0
    assert {"cryptographic", "evidence", "integrity"} <= set(result["matched_terms"])
    assert "primary-source preference" in result["reason"]


@pytest.mark.asyncio
async def test_generic_research_query_is_rejected_before_search():
    result = await research_agent.investigate("run for research")
    assert result["status"] == "insufficient_query_specificity"
    assert result["source_count"] == 0
    assert result["sources"] == []
    assert "specific subject" in result["quality_notice"]
