"""API integration tests for TAS."""
import os
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

from backend.config import get_settings
get_settings.cache_clear()

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from backend.database import Base, get_db
from backend import models  # noqa: F401
from backend.main import app
from fastapi.testclient import TestClient
import pytest

engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=__import__("sqlalchemy.pool", fromlist=["StaticPool"]).StaticPool)

@event.listens_for(engine, "connect")
def _fk(dbapi_conn, _):
    cursor = dbapi_conn.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base.metadata.create_all(bind=engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_create_and_list_investigation():
    r = client.post("/api/investigations", json={
        "title": "Bridge Status Dispute",
        "description": "Source A closed. Source B reopened.",
        "category": "infrastructure",
        "evidence_texts": [
            "Official notice: The central bridge is closed as of 2026-12-01.",
            "Local news: The central bridge reopened on 2026-12-05.",
        ],
    })
    assert r.status_code == 201
    data = r.json()
    assert data["title"] == "Bridge Status Dispute"
    inv_id = data["id"]
    r2 = client.get("/api/investigations")
    assert r2.status_code == 200
    assert any(i["id"] == inv_id for i in r2.json())


def test_run_investigation_and_contradictions():
    r = client.post("/api/investigations", json={
        "title": "Temporal Conflict Case",
        "evidence_texts": [
            "The bridge is closed as of 2026-12-01. Official traffic advisory confirms closure.",
            "The bridge reopened on 2026-12-05. Commuters report normal traffic flow.",
        ],
    })
    inv_id = r.json()["id"]
    r2 = client.post(f"/api/investigations/{inv_id}/run")
    assert r2.status_code == 200
    report = r2.json()
    assert len(report["claims"]) >= 1
    assert report["assessment_hash"] is not None
    assert len(report["assessment_hash"]) == 64
    r3 = client.get(f"/api/investigations/{inv_id}/contradictions")
    assert r3.status_code == 200


def test_evidence_hash_integrity():
    r = client.post("/api/investigations", json={
        "title": "Hash Test",
        "evidence_texts": ["Exact content for hashing verification test case one."],
    })
    inv_id = r.json()["id"]
    client.post(f"/api/investigations/{inv_id}/run")
    r2 = client.get(f"/api/investigations/{inv_id}/evidence")
    assert r2.status_code == 200
    evidence = r2.json()
    assert len(evidence) >= 1
    assert evidence[0]["integrity_ok"] is True
    assert len(evidence[0]["content_hash"]) == 64


def test_verification_and_dispute():
    r = client.post("/api/investigations", json={
        "title": "Verify Test",
        "evidence_texts": ["Claim: event occurred on Monday."],
    })
    inv_id = r.json()["id"]
    client.post(f"/api/investigations/{inv_id}/run")
    detail = client.get(f"/api/investigations/{inv_id}").json()
    assessments = detail.get("assessments") or []
    as_id = assessments[0]["id"] if assessments else "as_unknown"
    r2 = client.post(f"/api/investigations/{inv_id}/verify", json={
        "assessment_id": as_id,
        "reviewer": "g1reviewer000000000000000000000000000",
        "verdict": "agree",
        "comment": "Evidence appears consistent.",
    })
    assert r2.status_code == 201
    r3 = client.post(f"/api/investigations/{inv_id}/disputes", json={
        "assessment_id": as_id,
        "challenger": "g1challenger00000000000000000000000",
        "reason": "Missing temporal context from secondary source.",
    })
    assert r3.status_code == 201


def test_analytics_overview():
    r = client.get("/api/analytics/overview")
    assert r.status_code == 200
    assert "total_investigations" in r.json()


def test_blockchain_status():
    r = client.get("/api/blockchain/status")
    assert r.status_code == 200
    assert "connected" in r.json()
