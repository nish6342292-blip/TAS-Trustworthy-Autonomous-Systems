from typing import Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend.config import settings
from backend.agents.orchestrator import tas_orchestrator
from backend.database_service import tas_database
from backend.models import initialize_models
from backend.services.ai_analysis import analyze_research
from backend.services.gno_rpc import inspect_gno_transaction, read_gno_node_status
from backend.services.gno_registry import registry_count, registry_evidence, registry_verify


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Autonomous AI Intelligence and On-chain Verification Network"
)

origins = [
    origin.strip()
    for origin in settings.CORS_ORIGINS.split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_models()
    yield


app.router.lifespan_context = lifespan


class ResearchRequest(BaseModel):
    question: str = Field(min_length=5, max_length=2000)


class InvestigationRequest(BaseModel):
    investigation_id: str = Field(min_length=1, max_length=100)
    title: str = Field(min_length=3, max_length=500)
    research_question: str = Field(min_length=5, max_length=2000)


class EvidenceRequest(BaseModel):
    investigation_id: str = Field(min_length=1, max_length=100)
    claim: str = Field(min_length=5, max_length=3000)
    source_url: str
    source_text: str = Field(min_length=5, max_length=10000)


class ContradictionRequest(BaseModel):
    claim_a: str = Field(min_length=3, max_length=3000)
    claim_b: str = Field(min_length=3, max_length=3000)


class VerificationRequest(BaseModel):
    evidence: dict[str, Any]


class ResearchAnalysisRequest(BaseModel):
    question: str = Field(min_length=5, max_length=2000)
    sources: list[dict[str, Any]] = Field(default_factory=list, max_length=8)


@app.get("/")
async def root():
    return {
        "project": "TAS",
        "name": "Trustworthy Autonomous Systems",
        "status": "online",
        "version": settings.APP_VERSION
    }


@app.get("/health")
async def health():
    agent_status = tas_orchestrator.get_status()
    agent_states = agent_status.get("agents", {}).values()
    agents_ready = bool(agent_status.get("agents")) and all(
        state == "ready" for state in agent_states
    )

    return {
        "status": "ok",
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
        "ai_engine": "ready" if agents_ready else "degraded",
        "agents_ready": agents_ready,
        "blockchain": "disabled" if not settings.GNO_ENABLED else "configured_unverified",
        "blockchain_enabled": settings.GNO_ENABLED,
        "chain_verification": "not_verified",
        "database": "sqlite",
        "ai_analysis": "configured" if settings.AI_PROVIDER.casefold() == "featherless" and bool(settings.FEATHERLESS_API_KEY) else "fallback",
    }


@app.get("/api")
async def api_status():
    return {
        "name": "TAS Intelligence API",
        "status": "operational",
        "modules": [
            "investigations",
            "evidence",
            "contradictions",
            "verification"
        ]
    }


@app.get("/api/agents/status")
async def agent_status():
    return tas_orchestrator.get_status()


@app.post("/api/research")
async def run_research(request: ResearchRequest):
    try:
        return await tas_orchestrator.run_research(request.question)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.post("/api/analysis")
async def analyze_research_sources(request: ResearchAnalysisRequest):
    return await analyze_research(request.question, request.sources)


@app.get("/api/chain/status")
async def chain_status():
    return {
        **(await read_gno_node_status()),
        "writes_enabled": settings.GNO_ENABLED,
        "realm_submission": "not_implemented_until_realm_deployment_is_validated",
    }


@app.get("/api/chain/registry/count")
async def chain_registry_count():
    try:
        return await registry_count()
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error))


@app.get("/api/chain/registry/evidence/{evidence_id}")
async def chain_registry_evidence(evidence_id: str):
    try:
        return await registry_evidence(evidence_id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error))


class ChainFingerprintRequest(BaseModel):
    evidence_id: str = Field(min_length=1, max_length=128)
    fingerprint: str = Field(min_length=64, max_length=64)


@app.post("/api/chain/registry/verify")
async def chain_registry_verify(request: ChainFingerprintRequest):
    try:
        return await registry_verify(request.evidence_id, request.fingerprint)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error))


@app.get("/api/chain/transactions/{tx_hash}")
async def chain_transaction(tx_hash: str):
    try:
        return await inspect_gno_transaction(tx_hash)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.post("/api/investigations")
async def create_investigation(request: InvestigationRequest):
    try:
        return tas_database.create_investigation(
            request.investigation_id,
            request.title,
            request.research_question
        )
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))


@app.get("/api/investigations")
async def list_investigations():
    return tas_database.list_investigations()


@app.get("/api/investigations/{investigation_id}")
async def get_investigation(investigation_id: str):
    result = tas_database.get_investigation(investigation_id)

    if not result:
        raise HTTPException(status_code=404, detail="Investigation not found.")

    return result


@app.post("/api/evidence")
async def register_evidence(request: EvidenceRequest):
    try:
        result = await tas_orchestrator.register_evidence(
            request.investigation_id,
            request.claim,
            request.source_url,
            request.source_text
        )

        saved = tas_database.save_evidence(
            evidence_id=result["evidence_id"],
            investigation_id=result["investigation_id"],
            claim=result["claim"],
            source_url=result["source_url"],
            source_text=result["source_text"],
            reliability=result["reliability"]
        )

        return {
            **result,
            "fingerprint": saved["fingerprint"],
            "algorithm": saved["algorithm"],
            "database": "saved"
        }

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.get("/api/evidence/integrity-audit")
async def evidence_integrity_audit():
    """Read-only integrity audit of all locally stored evidence."""
    return tas_database.audit_evidence_integrity()


@app.get("/api/investigations/{investigation_id}/evidence")
async def list_evidence(investigation_id: str):
    investigation = tas_database.get_investigation(investigation_id)

    if not investigation:
        raise HTTPException(status_code=404, detail="Investigation not found.")

    return tas_database.list_evidence(investigation_id)


@app.post("/api/contradictions")
async def compare_claims(request: ContradictionRequest):
    try:
        return await tas_orchestrator.compare_claims(
            request.claim_a,
            request.claim_b
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.post("/api/verification")
async def verify_evidence(request: VerificationRequest):
    try:
        evidence = request.evidence
        evidence_id = evidence.get("evidence_id")

        if not evidence_id:
            raise HTTPException(
                status_code=400,
                detail="evidence_id is required."
            )

        result = await tas_orchestrator.fingerprint_evidence(
            evidence
        )

        try:
            stored = tas_database.store_fingerprint(
                evidence_id=evidence_id,
                algorithm=result["algorithm"],
                fingerprint=result["fingerprint"]
            )
            verification_mode = "new_fingerprint_stored"

        except ValueError as error:
            if "already has a trusted fingerprint" not in str(error):
                raise

            stored = tas_database.verify_fingerprint(
                evidence_id=evidence_id,
                submitted_fingerprint=result["fingerprint"]
            )
            verification_mode = "existing_fingerprint_compared"

        return {
            **result,
            "verified": stored.get("verified", False),
            "verification_mode": verification_mode,
            "database": stored
        }

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


class FingerprintComparisonRequest(BaseModel):
    evidence_id: str = Field(min_length=1, max_length=100)
    fingerprint: str = Field(min_length=64, max_length=64)


@app.post("/api/verification/compare")
async def compare_fingerprint(request: FingerprintComparisonRequest):
    try:
        return tas_database.verify_fingerprint(
            evidence_id=request.evidence_id,
            submitted_fingerprint=request.fingerprint
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
