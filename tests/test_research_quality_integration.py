import pytest

from backend.services.research_quality import (
    canonicalize_url,
    classify_source,
    score_relevance,
    validate_public_http_url,
)


def test_canonicalize_url_removes_tracking_and_fragment():
    assert canonicalize_url(
        "HTTPS://Example.COM/report/?utm_source=newsletter&id=7#section"
    ) == "https://example.com/report?id=7"


def test_relevance_penalizes_unrelated_acronym_match():
    relevant = score_relevance(
        "cybersecurity risks of AI generated misinformation",
        "AI misinformation cybersecurity threats",
        "Government report on synthetic media",
        "This report documents cybersecurity threats from AI generated misinformation.",
        "https://www.cisa.gov/example",
    )
    unrelated = score_relevance(
        "cybersecurity risks of AI generated misinformation",
        "Tasmania RTI regime",
        "Freedom of information legislation",
        "This page discusses public records access in Tasmania.",
        "https://example.org/tasmania",
    )
    assert relevant["score"] > unrelated["score"]
    assert "cybersecurity" in relevant["matched_terms"]


def test_primary_source_domain_is_classified():
    assert classify_source("https://www.cisa.gov/news-events") == "government"


def test_private_and_loopback_addresses_are_blocked():
    with pytest.raises(ValueError):
        validate_public_http_url("http://127.0.0.1/admin")
    with pytest.raises(ValueError):
        validate_public_http_url("http://10.0.0.4/private")


def test_non_http_url_is_rejected():
    with pytest.raises(ValueError):
        canonicalize_url("file:///etc/passwd")
