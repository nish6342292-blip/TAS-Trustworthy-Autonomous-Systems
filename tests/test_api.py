import uuid

from fastapi.testclient import TestClient

from backend.main import app
from backend.models import initialize_models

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
