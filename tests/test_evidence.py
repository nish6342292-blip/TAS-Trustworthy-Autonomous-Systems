"""Evidence fingerprint tests."""
from backend.services.evidence import (
    sha256_hex, evidence_fingerprint, verify_content_hash,
    assessment_fingerprint, make_evidence_bundle,
)


def test_sha256_deterministic():
    h1 = sha256_hex("hello world")
    h2 = sha256_hex("hello world")
    assert h1 == h2
    assert len(h1) == 64


def test_tamper_detection():
    content = "Original evidence body text."
    fp = evidence_fingerprint(content, source_ref="https://src.example")
    assert verify_content_hash(content, fp["content_hash"]) is True
    assert verify_content_hash(content + " tampered", fp["content_hash"]) is False


def test_assessment_fingerprint_stable():
    report = {
        "investigation_id": "inv1",
        "summary": "Test summary",
        "confidence": 60,
        "claims": [{"id": "c1", "text": "A", "confidence": 50}],
        "contradictions": [],
        "evidence_hashes": ["aaa", "bbb"],
    }
    h1 = assessment_fingerprint(report)
    h2 = assessment_fingerprint(report)
    assert h1 == h2
    assert len(h1) == 64


def test_bundle_has_hash():
    bundle = make_evidence_bundle(
        investigation={"id": "inv1", "title": "T", "status": "open", "assessment_hash": None},
        evidence_list=[{"id": "e1", "content_hash": "abc", "source_ref": "s", "evidence_type": "text"}],
        claims=[],
        contradictions=[],
        assessment=None,
        verifications=[],
    )
    assert "bundle_hash" in bundle
    assert len(bundle["bundle_hash"]) == 64
