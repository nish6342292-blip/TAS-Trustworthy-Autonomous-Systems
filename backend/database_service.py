import hashlib
import hmac
import json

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

            canonical_evidence = {
                "evidence_id": evidence_id,
                "investigation_id": investigation_id,
                "claim": claim,
                "source_url": source_url,
                "source_text": source_text,
            }
            canonical_json = json.dumps(
                canonical_evidence,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
            )
            computed_fingerprint = hashlib.sha256(
                canonical_json.encode("utf-8")
            ).hexdigest()

            if fingerprint is not None and fingerprint.lower() != computed_fingerprint:
                raise ValueError(
                    "Supplied fingerprint does not match the evidence content."
                )

            record = Evidence(
                evidence_id=evidence_id,
                investigation_id=investigation_id,
                claim=claim,
                source_url=source_url,
                source_text=source_text,
                reliability=reliability,
                fingerprint=computed_fingerprint
            )

            verification = VerificationRecord(
                evidence_id=evidence_id,
                algorithm="SHA-256",
                fingerprint=computed_fingerprint
            )

            db.add(record)
            db.add(verification)
            db.commit()
            db.refresh(record)

            return {
                "evidence_id": record.evidence_id,
                "investigation_id": record.investigation_id,
                "claim": record.claim,
                "source_url": record.source_url,
                "reliability": record.reliability,
                "fingerprint": record.fingerprint,
                "algorithm": "SHA-256"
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

            # Rebuild the exact canonical payload used when the fingerprint
            # was created. Comparing only the submitted digest to the stored
            # digest would miss edits to the underlying SQLite evidence row.
            canonical_evidence = {
                "evidence_id": record.evidence_id,
                "investigation_id": record.investigation_id,
                "claim": record.claim,
                "source_url": record.source_url,
                "source_text": record.source_text,
            }
            canonical_json = json.dumps(
                canonical_evidence,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
            )
            current_fingerprint = hashlib.sha256(
                canonical_json.encode("utf-8")
            ).hexdigest()

            record_matches_fingerprint = hmac.compare_digest(
                record.fingerprint.lower(), current_fingerprint
            )
            submitted_matches_fingerprint = hmac.compare_digest(
                record.fingerprint.lower(), submitted_fingerprint.lower()
            )
            verified = (
                record_matches_fingerprint and submitted_matches_fingerprint
            )

            if not record_matches_fingerprint:
                integrity_status = "evidence_modified"
            elif not submitted_matches_fingerprint:
                integrity_status = "submitted_fingerprint_mismatch"
            else:
                integrity_status = "intact"

            return {
                "evidence_id": evidence_id,
                "algorithm": "SHA-256",
                "verified": verified,
                "integrity_status": integrity_status,
                "stored_fingerprint": record.fingerprint,
                "current_fingerprint": current_fingerprint,
                "submitted_fingerprint": submitted_fingerprint,
            }


    def update_chain_status(
        self,
        evidence_id: str,
        chain_status: str,
        chain_tx_hash: str | None = None,
        chain_height: int | None = None,
        chain_registered_by: str | None = None,
        chain_error: str | None = None
    ):
        allowed_statuses = {
            "not_submitted",
            "pending",
            "confirmed",
            "failed"
        }

        if chain_status not in allowed_statuses:
            raise ValueError("Invalid blockchain status.")

        with SessionLocal() as db:
            record = db.query(Evidence).filter_by(
                evidence_id=evidence_id
            ).first()

            if not record:
                raise ValueError("Evidence does not exist.")

            if record.chain_status == "confirmed":
                if chain_status != "confirmed":
                    raise ValueError(
                        "Confirmed blockchain records cannot be downgraded."
                    )

                if (
                    (chain_tx_hash is not None and chain_tx_hash != record.chain_tx_hash)
                    or (chain_height is not None and chain_height != record.chain_height)
                    or (
                        chain_registered_by is not None
                        and chain_registered_by != record.chain_registered_by
                    )
                ):
                    raise ValueError(
                        "Confirmed blockchain records cannot be modified."
                    )

            record.chain_status = chain_status

            if chain_tx_hash is not None:
                record.chain_tx_hash = chain_tx_hash

            if chain_height is not None:
                record.chain_height = chain_height

            if chain_registered_by is not None:
                record.chain_registered_by = chain_registered_by

            record.chain_error = chain_error

            db.commit()
            db.refresh(record)

            return {
                "evidence_id": record.evidence_id,
                "chain_status": record.chain_status,
                "chain_tx_hash": record.chain_tx_hash,
                "chain_height": record.chain_height,
                "chain_registered_by": record.chain_registered_by,
                "chain_error": record.chain_error
            }

    def get_evidence(self, evidence_id: str):
        with SessionLocal() as db:
            record = db.query(Evidence).filter_by(
                evidence_id=evidence_id
            ).first()

            if not record:
                return None

            return {
                "evidence_id": record.evidence_id,
                "investigation_id": record.investigation_id,
                "claim": record.claim,
                "source_url": record.source_url,
                "reliability": record.reliability,
                "fingerprint": record.fingerprint,
                "chain_status": record.chain_status,
                "chain_tx_hash": record.chain_tx_hash,
                "chain_height": record.chain_height,
                "chain_registered_by": record.chain_registered_by,
                "chain_error": record.chain_error,
                "created_at": record.created_at.isoformat()
            }



    def audit_evidence_integrity(self):
        """Read-only integrity audit of every evidence record."""
        with SessionLocal() as db:
            records = db.query(Evidence).order_by(Evidence.id.asc()).all()
            results = []

            counts = {
                "intact": 0,
                "missing": 0,
                "malformed": 0,
                "mismatch": 0,
                "history_mismatch": 0,
            }

            for record in records:
                canonical_evidence = {
                    "evidence_id": record.evidence_id,
                    "investigation_id": record.investigation_id,
                    "claim": record.claim,
                    "source_url": record.source_url,
                    "source_text": record.source_text,
                }

                canonical_json = json.dumps(
                    canonical_evidence,
                    sort_keys=True,
                    separators=(",", ":"),
                    ensure_ascii=False,
                )
                current_fingerprint = hashlib.sha256(
                    canonical_json.encode("utf-8")
                ).hexdigest()

                stored = record.fingerprint

                if stored is None or stored == "":
                    status = "missing"
                elif (
                    not isinstance(stored, str)
                    or len(stored) != 64
                    or any(c not in "0123456789abcdefABCDEF" for c in stored)
                ):
                    status = "malformed"
                elif not hmac.compare_digest(
                    stored.lower(), current_fingerprint
                ):
                    status = "mismatch"
                else:
                    status = "intact"

                counts[status] += 1

                history = db.query(VerificationRecord).filter_by(
                    evidence_id=record.evidence_id
                ).order_by(VerificationRecord.id.asc()).all()

                history_mismatch = any(
                    not isinstance(item.algorithm, str)
                    or item.algorithm.upper().replace("_", "-") != "SHA-256"
                    or not isinstance(item.fingerprint, str)
                    or len(item.fingerprint) != 64
                    or any(
                        c not in "0123456789abcdefABCDEF"
                        for c in item.fingerprint
                    )
                    or not hmac.compare_digest(
                        item.fingerprint.lower(), current_fingerprint
                    )
                    for item in history
                )

                if history_mismatch:
                    counts["history_mismatch"] += 1

                results.append({
                    "evidence_id": record.evidence_id,
                    "investigation_id": record.investigation_id,
                    "status": status,
                    "algorithm": "SHA-256",
                    "stored_fingerprint": stored,
                    "computed_fingerprint": current_fingerprint,
                    "history_records": len(history),
                    "history_mismatch": history_mismatch,
                    "chain_status": record.chain_status,
                    "created_at": (
                        record.created_at.isoformat()
                        if record.created_at else None
                    ),
                })

            return {
                "audit_type": "read_only_evidence_integrity",
                "read_only": True,
                "records_audited": len(results),
                "counts": counts,
                "records": results,
            }

tas_database = TASDatabaseService()
