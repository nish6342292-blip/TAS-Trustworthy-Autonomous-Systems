import uuid

from fastapi.testclient import TestClient

from backend import database_service
from backend.main import app
from backend.models import Evidence, initialize_models

# TestClient without a context manager does not run FastAPI lifespan hooks.
# Initialize the isolated CI database schema explicitly for these module tests.
initialize_models()
client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["ai_engine"] in {"ready", "degraded"}
    assert response.json()["chain_verification"] == "not_verified"
    assert response.json()["blockchain"] in {"disabled", "configured_unverified"}


def test_api_status():
    response = client.get("/api")
    assert response.status_code == 200
    assert response.json()["status"] == "operational"


def test_agents_status():
    response = client.get("/api/agents/status")
    assert response.status_code == 200
    assert response.json()["status"] == "operational"


def test_create_and_retrieve_investigation():
    investigation_id = f"TEST-{uuid.uuid4().hex[:12]}"

    payload = {
        "investigation_id": investigation_id,
        "title": "Automated API Test",
        "research_question": "Can blockchain improve AI research transparency?"
    }

    created = client.post("/api/investigations", json=payload)
    assert created.status_code == 200
    assert created.json()["investigation_id"] == investigation_id

    retrieved = client.get(f"/api/investigations/{investigation_id}")
    assert retrieved.status_code == 200
    assert retrieved.json()["title"] == payload["title"]


def test_evidence_registration_and_persistence():
    investigation_id = f"TEST-{uuid.uuid4().hex[:12]}"

    client.post(
        "/api/investigations",
        json={
            "investigation_id": investigation_id,
            "title": "Evidence API Test",
            "research_question": "Can cryptographic hashes detect data changes?"
        }
    )

    response = client.post(
        "/api/evidence",
        json={
            "investigation_id": investigation_id,
            "claim": "Cryptographic hashes can help detect changes in recorded data.",
            "source_url": "https://example.com/research",
            "source_text": "A cryptographic hash produces a digest from input data."
        }
    )

    assert response.status_code == 200
    assert response.json()["database"] == "saved"

    evidence = client.get(
        f"/api/investigations/{investigation_id}/evidence"
    )

    assert evidence.status_code == 200
    assert len(evidence.json()) == 1


def test_missing_investigation_returns_404():
    response = client.get(
        f"/api/investigations/MISSING-{uuid.uuid4().hex}"
    )
    assert response.status_code == 404


def test_contradiction_endpoint():
    response = client.post(
        "/api/contradictions",
        json={
            "claim_a": "Blockchain improves transparency.",
            "claim_b": "Blockchain does not improve transparency."
        }
    )

    assert response.status_code == 200
    assert response.json()["status"] == "completed"
    assert response.json()["comparison"] == "requires_review"


def test_invalid_research_request():
    response = client.post(
        "/api/research",
        json={"question": "AI"}
    )
    assert response.status_code == 422



def test_evidence_registration_verification_and_integrity_audit_end_to_end():
    """Exercise evidence registration, fingerprint verification, and audit via FastAPI."""

    investigation_id = f"TEST-E2E-{uuid.uuid4().hex[:12]}"
    source_text = "Original API end-to-end evidence content."

    created = client.post(
        "/api/investigations",
        json={
            "investigation_id": investigation_id,
            "title": "Evidence Integrity API E2E",
            "research_question": "Can the API detect evidence tampering?"
        }
    )
    assert created.status_code == 200

    registered = client.post(
        "/api/evidence",
        json={
            "investigation_id": investigation_id,
            "claim": "A SHA-256 digest can help detect changes to evidence.",
            "source_url": "https://example.com/tas-integrity-e2e",
            "source_text": source_text
        }
    )
    assert registered.status_code == 200
    registered_data = registered.json()
    assert registered_data["database"] == "saved"
    assert registered_data["algorithm"] == "SHA-256"

    evidence_id = registered_data["evidence_id"]
    fingerprint = registered_data["fingerprint"]
    assert len(fingerprint) == 64

    verification = client.post(
        "/api/verification/compare",
        json={
            "evidence_id": evidence_id,
            "fingerprint": fingerprint
        }
    )
    assert verification.status_code == 200
    assert verification.json()["verified"] is True
    assert verification.json()["integrity_status"] == "intact"

    audit = client.get("/api/evidence/integrity-audit")
    assert audit.status_code == 200
    audit_data = audit.json()
    assert audit_data["read_only"] is True
    assert audit_data["audit_type"] == "read_only_evidence_integrity"

    audit_record = next(
        item for item in audit_data["records"]
        if item["evidence_id"] == evidence_id
    )
    assert audit_record["status"] == "intact"
    assert "source_text" not in audit_record

    with database_service.SessionLocal() as db:
        record = db.query(Evidence).filter_by(
            evidence_id=evidence_id
        ).first()
        assert record is not None
        record.source_text = "Tampered API end-to-end evidence content."
        db.commit()

    tampered_audit = client.get("/api/evidence/integrity-audit")
    assert tampered_audit.status_code == 200
    tampered_data = tampered_audit.json()
    tampered_record = next(
        item for item in tampered_data["records"]
        if item["evidence_id"] == evidence_id
    )
    assert tampered_record["status"] == "mismatch"
    assert tampered_record["stored_fingerprint"] == fingerprint
    assert tampered_record["computed_fingerprint"] != fingerprint
    assert tampered_record["history_mismatch"] is True
    assert tampered_data["counts"]["mismatch"] >= 1
    assert tampered_data["counts"]["history_mismatch"] >= 1
    assert "Tampered API end-to-end evidence content." not in str(tampered_data)

    after_tamper_verification = client.post(
        "/api/verification/compare",
        json={
            "evidence_id": evidence_id,
            "fingerprint": fingerprint
        }
    )
    assert after_tamper_verification.status_code == 200
    assert after_tamper_verification.json()["verified"] is False
    assert after_tamper_verification.json()["integrity_status"] == "evidence_modified"
