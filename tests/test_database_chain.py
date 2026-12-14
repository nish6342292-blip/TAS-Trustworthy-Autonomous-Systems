import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.database import Base
import backend.database_service as database_service
from backend.models import Investigation, Evidence


@pytest.fixture
def isolated_service(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )
    Base.metadata.create_all(bind=engine)

    TestSession = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine
    )
    monkeypatch.setattr(database_service, "SessionLocal", TestSession)

    with TestSession() as db:
        investigation = Investigation(
            investigation_id="TEST-CHAIN-INV-001",
            title="Chain status test",
            research_question="Test safe chain status updates"
        )
        db.add(investigation)
        db.flush()

        db.add(Evidence(
            evidence_id="TEST-CHAIN-EVD-001",
            investigation_id=investigation.investigation_id,
            claim="Test evidence",
            source_url="https://example.com/test",
            source_text="Test source text",
            fingerprint="a" * 64
        ))
        db.commit()

    yield database_service.TASDatabaseService()

    engine.dispose()


def test_chain_status_can_be_set_to_pending(isolated_service):
    result = isolated_service.update_chain_status(
        "TEST-CHAIN-EVD-001",
        "pending"
    )
    assert result["chain_status"] == "pending"


def test_chain_status_can_be_confirmed(isolated_service):
    isolated_service.update_chain_status(
        "TEST-CHAIN-EVD-001",
        "pending"
    )
    result = isolated_service.update_chain_status(
        "TEST-CHAIN-EVD-001",
        "confirmed",
        chain_tx_hash="test-transaction-hash",
        chain_height=12,
        chain_registered_by="g1test"
    )
    assert result["chain_status"] == "confirmed"
    assert result["chain_tx_hash"] == "test-transaction-hash"
    assert result["chain_height"] == 12
    assert result["chain_registered_by"] == "g1test"


def test_confirmed_record_cannot_be_downgraded(isolated_service):
    isolated_service.update_chain_status(
        "TEST-CHAIN-EVD-001",
        "confirmed",
        chain_tx_hash="original-hash",
        chain_height=12
    )

    with pytest.raises(ValueError, match="cannot be downgraded"):
        isolated_service.update_chain_status(
            "TEST-CHAIN-EVD-001",
            "failed"
        )


def test_confirmed_record_cannot_have_metadata_overwritten(isolated_service):
    isolated_service.update_chain_status(
        "TEST-CHAIN-EVD-001",
        "confirmed",
        chain_tx_hash="original-hash",
        chain_height=12
    )

    with pytest.raises(ValueError, match="cannot be modified"):
        isolated_service.update_chain_status(
            "TEST-CHAIN-EVD-001",
            "confirmed",
            chain_tx_hash="replacement-hash",
            chain_height=99
        )


def test_invalid_chain_status_is_rejected(isolated_service):
    with pytest.raises(ValueError, match="Invalid blockchain status"):
        isolated_service.update_chain_status(
            "TEST-CHAIN-EVD-001",
            "unknown"
        )


def test_missing_evidence_is_rejected(isolated_service):
    with pytest.raises(ValueError, match="Evidence does not exist"):
        isolated_service.update_chain_status(
            "MISSING-EVIDENCE",
            "pending"
        )


def test_fingerprint_verification_recomputes_persisted_evidence(isolated_service):
    import hashlib
    import json
    from backend import database_service as service_module

    with service_module.SessionLocal() as db:
        record = db.query(Evidence).filter_by(
            evidence_id="TEST-CHAIN-EVD-001"
        ).first()
        payload = {
            "evidence_id": record.evidence_id,
            "investigation_id": record.investigation_id,
            "claim": record.claim,
            "source_url": record.source_url,
            "source_text": record.source_text,
        }
        canonical = json.dumps(
            payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        )
        expected = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        record.fingerprint = expected
        db.commit()

    result = isolated_service.verify_fingerprint(
        "TEST-CHAIN-EVD-001", expected
    )
    assert result["verified"] is True
    assert result["integrity_status"] == "intact"
    assert result["current_fingerprint"] == expected


def test_fingerprint_verification_detects_database_tampering(isolated_service):
    from backend import database_service as service_module

    with service_module.SessionLocal() as db:
        record = db.query(Evidence).filter_by(
            evidence_id="TEST-CHAIN-EVD-001"
        ).first()
        record.fingerprint = "a" * 64
        db.commit()

    result = isolated_service.verify_fingerprint(
        "TEST-CHAIN-EVD-001", "a" * 64
    )
    assert result["verified"] is False
    assert result["integrity_status"] == "evidence_modified"
