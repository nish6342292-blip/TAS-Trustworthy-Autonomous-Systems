from sqlalchemy.orm import Session

from backend.database import SessionLocal
from backend.models import (
    Investigation,
    Evidence,
    VerificationRecord
)


class TASDatabaseService:

    def create_investigation(
        self,
        investigation_id: str,
        title: str,
        research_question: str
    ):
        with SessionLocal() as db:
            existing = db.query(Investigation).filter_by(
                investigation_id=investigation_id
            ).first()

            if existing:
                raise ValueError("Investigation ID already exists.")

            record = Investigation(
                investigation_id=investigation_id,
                title=title,
                research_question=research_question,
                status="created"
            )

            db.add(record)
            db.commit()
            db.refresh(record)

            return {
                "investigation_id": record.investigation_id,
                "title": record.title,
                "status": record.status
            }

    def get_investigation(self, investigation_id: str):
        with SessionLocal() as db:
            record = db.query(Investigation).filter_by(
                investigation_id=investigation_id
            ).first()

            if not record:
                return None

            return {
                "investigation_id": record.investigation_id,
                "title": record.title,
                "research_question": record.research_question,
                "status": record.status,
                "created_at": record.created_at.isoformat()
            }

    def list_investigations(self):
        with SessionLocal() as db:
            records = db.query(Investigation).order_by(
                Investigation.id.desc()
            ).all()

            return [
                {
                    "investigation_id": item.investigation_id,
                    "title": item.title,
                    "research_question": item.research_question,
                    "status": item.status,
                    "created_at": item.created_at.isoformat()
                }
                for item in records
            ]

    def save_evidence(
        self,
        evidence_id: str,
        investigation_id: str,
        claim: str,
        source_url: str,
        source_text: str,
        reliability: str = "unassessed",
        fingerprint: str | None = None
    ):
        with SessionLocal() as db:
            investigation = db.query(Investigation).filter_by(
                investigation_id=investigation_id
            ).first()

            if not investigation:
                raise ValueError("Investigation does not exist.")

            existing = db.query(Evidence).filter_by(
                evidence_id=evidence_id
            ).first()

            if existing:
                raise ValueError("Evidence ID already exists.")

            record = Evidence(
                evidence_id=evidence_id,
                investigation_id=investigation_id,
                claim=claim,
                source_url=source_url,
                source_text=source_text,
                reliability=reliability,
                fingerprint=fingerprint
            )

            db.add(record)
            db.commit()
            db.refresh(record)

            return {
                "evidence_id": record.evidence_id,
                "investigation_id": record.investigation_id,
                "claim": record.claim,
                "source_url": record.source_url,
                "reliability": record.reliability,
                "fingerprint": record.fingerprint
            }

    def list_evidence(self, investigation_id: str):
        with SessionLocal() as db:
            records = db.query(Evidence).filter_by(
                investigation_id=investigation_id
            ).order_by(Evidence.id.desc()).all()

            return [
                {
                    "evidence_id": item.evidence_id,
                    "investigation_id": item.investigation_id,
                    "claim": item.claim,
                    "source_url": item.source_url,
                    "reliability": item.reliability,
                    "fingerprint": item.fingerprint,
                    "created_at": item.created_at.isoformat()
                }
                for item in records
            ]

    def store_fingerprint(
        self,
        evidence_id: str,
        algorithm: str,
        fingerprint: str
    ):
        with SessionLocal() as db:
            record = db.query(Evidence).filter_by(
                evidence_id=evidence_id
            ).first()

            if not record:
                raise ValueError("Evidence does not exist.")

            if record.fingerprint:
                raise ValueError(
                    "Evidence already has a trusted fingerprint. "
                    "Use comparison instead of replacing it."
                )

            record.fingerprint = fingerprint

            verification = VerificationRecord(
                evidence_id=evidence_id,
                algorithm=algorithm,
                fingerprint=fingerprint
            )

            db.add(verification)
            db.commit()
            db.refresh(record)

            return {
                "evidence_id": record.evidence_id,
                "algorithm": algorithm,
                "fingerprint": record.fingerprint,
                "stored": True
            }

    def verify_fingerprint(
        self,
        evidence_id: str,
        submitted_fingerprint: str
    ):
        with SessionLocal() as db:
            record = db.query(Evidence).filter_by(
                evidence_id=evidence_id
            ).first()

            if not record:
                raise ValueError("Evidence does not exist.")

            if not record.fingerprint:
                raise ValueError(
                    "Evidence has no trusted fingerprint yet."
                )

            matches = record.fingerprint == submitted_fingerprint

            return {
                "evidence_id": evidence_id,
                "algorithm": "SHA-256",
                "verified": matches,
                "integrity_status": (
                    "intact" if matches else "changed"
                ),
                "stored_fingerprint": record.fingerprint,
                "submitted_fingerprint": submitted_fingerprint
            }


tas_database = TASDatabaseService()
