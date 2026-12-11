"""Pydantic schemas for TAS API request/response validation."""
from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field, field_validator


# ─── Investigation ───────────────────────────────────────────────────────────

class InvestigationCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=512)
    description: str = ""
    research_question: str = ""
    category: str = "general"
    source_refs: list[str] = Field(default_factory=list)
    evidence_texts: list[str] = Field(default_factory=list)


class InvestigationOut(BaseModel):
    id: str
    title: str
    description: str
    research_question: str
    category: str
    status: str
    creator_address: str | None = None
    assessment_hash: str | None = None
    assessment_summary: str | None = None
    confidence: int = 0
    on_chain_id: str | None = None
    tx_hash: str | None = None
    created_at: datetime
    updated_at: datetime
    evidence_count: int = 0
    claim_count: int = 0
    contradiction_count: int = 0
    verification_count: int = 0

    model_config = {"from_attributes": True}


class InvestigationDetail(InvestigationOut):
    evidence: list["EvidenceOut"] = []
    claims: list["ClaimOut"] = []
    contradictions: list["ContradictionOut"] = []
    assessments: list["AssessmentOut"] = []
    verifications: list["VerificationOut"] = []
    disputes: list["DisputeOut"] = []
    agent_events: list["AgentEventOut"] = []


# ─── Evidence ────────────────────────────────────────────────────────────────

class EvidenceCreate(BaseModel):
    source_ref: str = ""
    content: str = Field(..., min_length=1)
    evidence_type: str = "text"


class EvidenceOut(BaseModel):
    id: str
    investigation_id: str
    source_ref: str
    content_hash: str
    evidence_type: str
    integrity_ok: bool
    collector: str | None = None
    on_chain_id: str | None = None
    collected_at: datetime
    content_preview: str | None = None

    model_config = {"from_attributes": True}


# ─── Claim ───────────────────────────────────────────────────────────────────

class ClaimOut(BaseModel):
    id: str
    investigation_id: str
    text: str
    source_ref: str
    confidence: int
    support_ids: list[str] = []
    contradict_ids: list[str] = []
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ─── Contradiction ───────────────────────────────────────────────────────────

class ContradictionOut(BaseModel):
    id: str
    investigation_id: str
    claim_a_id: str
    claim_b_id: str
    evidence_ids: list[str] = []
    contradiction_type: str
    explanation: str
    confidence: int
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ─── Assessment ──────────────────────────────────────────────────────────────

class AssessmentOut(BaseModel):
    id: str
    investigation_id: str
    report_hash: str
    summary: str
    confidence: int
    submitter: str | None = None
    on_chain_id: str | None = None
    created_at: datetime
    full_report: dict[str, Any] | None = None

    model_config = {"from_attributes": True}


# ─── Verification ────────────────────────────────────────────────────────────

class VerificationCreate(BaseModel):
    assessment_id: str
    reviewer: str = Field(..., min_length=3)
    verdict: str = Field(..., pattern="^(agree|disagree|partial)$")
    comment: str = ""
    blind: bool = False


class VerificationOut(BaseModel):
    id: str
    investigation_id: str
    assessment_id: str
    reviewer: str
    verdict: str
    comment: str
    blind: bool
    on_chain_id: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


# ─── Dispute ─────────────────────────────────────────────────────────────────

class DisputeCreate(BaseModel):
    assessment_id: str
    challenger: str = Field(..., min_length=3)
    reason: str = Field(..., min_length=5)


class DisputeOut(BaseModel):
    id: str
    investigation_id: str
    assessment_id: str
    challenger: str
    reason: str
    status: str
    resolver: str | None = None
    created_at: datetime
    resolved_at: datetime | None = None

    model_config = {"from_attributes": True}


# ─── Agent / Report ──────────────────────────────────────────────────────────

class AgentEventOut(BaseModel):
    id: str
    investigation_id: str
    agent_name: str
    event_type: str
    message: str
    payload: dict[str, Any] | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ReportOut(BaseModel):
    investigation_id: str
    title: str
    status: str
    summary: str
    confidence: int
    assessment_hash: str | None
    claims: list[ClaimOut]
    contradictions: list[ContradictionOut]
    evidence_hashes: list[str]
    agent_timeline: list[AgentEventOut]
    disclaimer: str = (
        "AI-generated assessment. Not independently verified fact. "
        "Contradiction analysis preserves unresolved disagreement."
    )


# ─── Analytics / Blockchain ──────────────────────────────────────────────────

class AnalyticsOverview(BaseModel):
    total_investigations: int
    total_evidence: int
    total_claims: int
    total_contradictions: int
    total_verifications: int
    total_disputes: int
    open_investigations: int
    verified_investigations: int
    blockchain_connected: bool
    network: str
    realm_path: str


class BlockchainStatus(BaseModel):
    connected: bool
    network: str
    chain_id: str
    rpc: str
    realm_path: str
    message: str


class InvestigatorOut(BaseModel):
    address: str
    score: int
    verifications: int
    accepted: int
    disputed: int
    evidence_contrib: int
    last_active: datetime

    model_config = {"from_attributes": True}


class HealthOut(BaseModel):
    status: str
    version: str
    database: str
    gno_network: str
