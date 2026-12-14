from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey
)
from sqlalchemy.orm import relationship

from backend.database import Base, engine


def utc_now():
    return datetime.now(timezone.utc)


class Investigation(Base):
    __tablename__ = "investigations"

    id = Column(Integer, primary_key=True, index=True)
    investigation_id = Column(String(100), unique=True, nullable=False, index=True)
    title = Column(String(500), nullable=False)
    research_question = Column(Text, nullable=False)
    status = Column(String(50), default="created", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    evidence = relationship(
        "Evidence",
        back_populates="investigation",
        cascade="all, delete-orphan"
    )


class Evidence(Base):
    __tablename__ = "evidence"

    id = Column(Integer, primary_key=True, index=True)
    evidence_id = Column(String(100), unique=True, nullable=False, index=True)
    investigation_id = Column(
        String(100),
        ForeignKey("investigations.investigation_id"),
        nullable=False,
        index=True
    )
    claim = Column(Text, nullable=False)
    source_url = Column(Text, nullable=False)
    source_text = Column(Text, nullable=False)
    reliability = Column(String(50), default="unassessed", nullable=False)
    fingerprint = Column(String(64), nullable=True)
    chain_status = Column(String(30), default="not_submitted", nullable=False)
    chain_tx_hash = Column(String(128), nullable=True)
    chain_height = Column(Integer, nullable=True)
    chain_registered_by = Column(String(100), nullable=True)
    chain_error = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    investigation = relationship(
        "Investigation",
        back_populates="evidence"
    )


class VerificationRecord(Base):
    __tablename__ = "verification_records"

    id = Column(Integer, primary_key=True, index=True)
    evidence_id = Column(String(100), nullable=False, index=True)
    algorithm = Column(String(30), default="SHA-256", nullable=False)
    fingerprint = Column(String(64), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


def initialize_models():
    Base.metadata.create_all(bind=engine)


if __name__ == "__main__":
    initialize_models()
    print("TAS DATABASE TABLES CREATED SUCCESSFULLY")
    print("Tables:", list(Base.metadata.tables.keys()))
