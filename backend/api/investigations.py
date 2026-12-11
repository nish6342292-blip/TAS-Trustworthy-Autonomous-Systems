"""Investigation, evidence, report, verification, and dispute API."""
from __future__ import annotations
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, selectinload
from backend import models, schemas
from backend.database import get_db
from backend.services.evidence import new_id, evidence_fingerprint, verify_content_hash, assessment_fingerprint
from backend.agents.orchestrator import run_pipeline

router = APIRouter()


def _detail(db: Session, inv_id: str):
    inv = db.query(models.Investigation).options(
        selectinload(models.Investigation.evidence), selectinload(models.Investigation.claims),
        selectinload(models.Investigation.contradictions), selectinload(models.Investigation.assessments),
        selectinload(models.Investigation.verifications), selectinload(models.Investigation.disputes),
        selectinload(models.Investigation.agent_events),
    ).filter_by(id=inv_id).first()
    if not inv:
        raise HTTPException(404, "Investigation not found")
    return inv


def _serialize_inv(inv, db):
    return {"id": inv.id, "title": inv.title, "description": inv.description,
        "research_question": inv.research_question, "category": inv.category, "status": inv.status,
        "creator_address": inv.creator_address, "assessment_hash": inv.assessment_hash,
        "assessment_summary": inv.assessment_summary, "confidence": inv.confidence,
        "on_chain_id": inv.on_chain_id, "tx_hash": inv.tx_hash, "created_at": inv.created_at,
        "updated_at": inv.updated_at,
        "evidence_count": db.query(models.Evidence).filter_by(investigation_id=inv.id).count(),
        "claim_count": db.query(models.Claim).filter_by(investigation_id=inv.id).count(),
        "contradiction_count": db.query(models.Contradiction).filter_by(investigation_id=inv.id).count(),
        "verification_count": db.query(models.Verification).filter_by(investigation_id=inv.id).count()}


def _add_evidence(db, inv_id, content, source_ref, evidence_type):
    fp = evidence_fingerprint(content, source_ref, evidence_type)
    ev = db.query(models.Evidence).filter_by(investigation_id=inv_id, content_hash=fp["content_hash"]).first()
    if ev:
        return ev
    ev = models.Evidence(id=new_id("ev"), investigation_id=inv_id, source_ref=source_ref,
        content=content, content_hash=fp["content_hash"], evidence_type=evidence_type,
        provenance={"algorithm": "sha256", "metadata_hash": fp["metadata_hash"], "source_ref": source_ref},
        collector="user_submission", integrity_ok=True)
    db.add(ev)
    return ev


def _claim(c):
    return {"id": c.id, "investigation_id": c.investigation_id, "text": c.text, "source_ref": c.source_ref,
        "confidence": c.confidence, "support_ids": c.support_ids or [], "contradict_ids": c.contradict_ids or [],
        "status": c.status, "created_at": c.created_at}


def _cx(c):
    return {"id": c.id, "investigation_id": c.investigation_id, "claim_a_id": c.claim_a_id,
        "claim_b_id": c.claim_b_id, "evidence_ids": c.evidence_ids or [],
        "contradiction_type": c.contradiction_type, "explanation": c.explanation,
        "confidence": c.confidence, "status": c.status, "created_at": c.created_at}


def _verification(v):
    return {"id": v.id, "investigation_id": v.investigation_id, "assessment_id": v.assessment_id,
        "reviewer": v.reviewer, "verdict": v.verdict, "comment": v.comment, "blind": v.blind,
        "on_chain_id": v.on_chain_id, "created_at": v.created_at}


@router.post("/investigations", status_code=201)
def create_investigation(body: schemas.InvestigationCreate, db: Session = Depends(get_db)):
    inv = models.Investigation(id=new_id("inv"), title=body.title, description=body.description,
        research_question=body.research_question, category=body.category, status="open")
    db.add(inv); db.flush()
    for i, content in enumerate(body.evidence_texts):
        _add_evidence(db, inv.id, content, body.source_refs[i] if i < len(body.source_refs) else f"submitted:text:{i+1}", "text")
    db.commit(); db.refresh(inv)
    return _serialize_inv(inv, db)


@router.get("/investigations")
def list_investigations(limit: int = 50, offset: int = 0, db: Session = Depends(get_db)):
    rows = db.query(models.Investigation).order_by(models.Investigation.created_at.desc()).offset(max(0, offset)).limit(max(1, min(limit, 100))).all()
    return [_serialize_inv(x, db) for x in rows]


@router.get("/investigations/{inv_id}")
def get_investigation(inv_id: str, db: Session = Depends(get_db)):
    inv = _detail(db, inv_id); result = _serialize_inv(inv, db)
    result.update({
        "evidence": [{"id": e.id, "investigation_id": e.investigation_id, "source_ref": e.source_ref,
            "content_hash": e.content_hash, "evidence_type": e.evidence_type,
            "integrity_ok": verify_content_hash(e.content, e.content_hash), "collector": e.collector,
            "on_chain_id": e.on_chain_id, "collected_at": e.collected_at, "content_preview": e.content[:240]} for e in inv.evidence],
        "claims": [_claim(c) for c in inv.claims], "contradictions": [_cx(c) for c in inv.contradictions],
        "assessments": [{"id": a.id, "investigation_id": a.investigation_id, "report_hash": a.report_hash,
            "summary": a.summary, "confidence": a.confidence, "submitter": a.submitter,
            "on_chain_id": a.on_chain_id, "created_at": a.created_at, "full_report": a.full_report} for a in inv.assessments],
        "verifications": [_verification(v) for v in inv.verifications],
        "disputes": [{"id": d.id, "investigation_id": d.investigation_id, "assessment_id": d.assessment_id,
            "challenger": d.challenger, "reason": d.reason, "status": d.status, "resolver": d.resolver,
            "created_at": d.created_at, "resolved_at": d.resolved_at} for d in inv.disputes],
        "agent_events": [{"id": e.id, "investigation_id": e.investigation_id, "agent_name": e.agent_name,
            "event_type": e.event_type, "message": e.message, "payload": e.payload, "created_at": e.created_at} for e in inv.agent_events]})
    return result


@router.post("/investigations/{inv_id}/evidence", status_code=201)
def add_evidence(inv_id: str, body: schemas.EvidenceCreate, db: Session = Depends(get_db)):
    _detail(db, inv_id); ev = _add_evidence(db, inv_id, body.content, body.source_ref, body.evidence_type)
    db.commit(); db.refresh(ev)
    return {"id": ev.id, "investigation_id": ev.investigation_id, "source_ref": ev.source_ref,
        "content_hash": ev.content_hash, "evidence_type": ev.evidence_type,
        "integrity_ok": verify_content_hash(ev.content, ev.content_hash), "collector": ev.collector,
        "on_chain_id": ev.on_chain_id, "collected_at": ev.collected_at, "content_preview": ev.content[:240]}


@router.get("/investigations/{inv_id}/evidence")
def list_evidence(inv_id: str, db: Session = Depends(get_db)):
    inv = _detail(db, inv_id)
    return [{"id": e.id, "investigation_id": e.investigation_id, "source_ref": e.source_ref,
        "content_hash": e.content_hash, "evidence_type": e.evidence_type,
        "integrity_ok": verify_content_hash(e.content, e.content_hash), "collector": e.collector,
        "on_chain_id": e.on_chain_id, "collected_at": e.collected_at, "content_preview": e.content[:240]} for e in inv.evidence]


@router.post("/investigations/{inv_id}/run")
def run_investigation(inv_id: str, db: Session = Depends(get_db)):
    inv = _detail(db, inv_id)
    evidence = [{"id": e.id, "content": e.content, "source_ref": e.source_ref, "content_hash": e.content_hash} for e in inv.evidence]
    report = run_pipeline(inv.title, inv.description, evidence)
    db.query(models.Claim).filter_by(investigation_id=inv_id).delete()
    db.query(models.Contradiction).filter_by(investigation_id=inv_id).delete()
    db.flush()
    ids = {}
    for c in report["claims"]:
        actual = new_id("cl"); ids[c["id"]] = actual
        db.add(models.Claim(id=actual, investigation_id=inv_id, text=c["text"], source_ref=c["source_ref"],
            confidence=c["confidence"], support_ids=c["support_ids"], contradict_ids=[], status="unverified"))
    db.flush()
    for cx in report["contradictions"]:
        db.add(models.Contradiction(id=new_id("cx"), investigation_id=inv_id,
            claim_a_id=ids.get(cx["claim_a_id"], ""), claim_b_id=ids.get(cx["claim_b_id"], ""),
            evidence_ids=cx["evidence_ids"], contradiction_type=cx["contradiction_type"],
            explanation=cx["explanation"], confidence=cx["confidence"], status="open"))
    for name in ("investigation", "collector", "extractor", "contradiction", "reliability", "independent_verifier", "reporter"):
        db.add(models.AgentEvent(id=new_id("evt"), investigation_id=inv_id, agent_name=name,
            event_type="completed", message=f"{name.replace('_', ' ').title()} stage completed",
            payload={"engine": "deterministic_fallback"}))
    report_hash = assessment_fingerprint({**report, "investigation_id": inv_id})
    assessment = models.Assessment(id=new_id("as"), investigation_id=inv_id, report_hash=report_hash,
        summary=report["summary"], full_report=report, confidence=report["confidence"])
    db.add(assessment); inv.assessment_hash = report_hash
    inv.assessment_summary = report["summary"]; inv.confidence = report["confidence"]; inv.status = "assessed"
    db.commit(); db.refresh(inv)
    detail = get_investigation(inv_id, db)
    return {**report, "investigation_id": inv_id, "status": inv.status,
        "assessment_hash": report_hash, "agent_timeline": detail["agent_events"]}


@router.get("/investigations/{inv_id}/contradictions")
def list_contradictions(inv_id: str, db: Session = Depends(get_db)):
    return [_cx(c) for c in _detail(db, inv_id).contradictions]


@router.post("/investigations/{inv_id}/verify", status_code=201)
def submit_verification(inv_id: str, body: schemas.VerificationCreate, db: Session = Depends(get_db)):
    _detail(db, inv_id)
    assessment = db.query(models.Assessment).filter_by(id=body.assessment_id, investigation_id=inv_id).first()
    if not assessment: raise HTTPException(404, "Assessment not found for this investigation")
    row = models.Verification(id=new_id("vr"), investigation_id=inv_id, assessment_id=body.assessment_id,
        reviewer=body.reviewer, verdict=body.verdict, comment=body.comment, blind=body.blind)
    db.add(row); db.commit(); db.refresh(row)
    return _verification(row)


@router.post("/investigations/{inv_id}/disputes", status_code=201)
def create_dispute(inv_id: str, body: schemas.DisputeCreate, db: Session = Depends(get_db)):
    _detail(db, inv_id)
    assessment = db.query(models.Assessment).filter_by(id=body.assessment_id, investigation_id=inv_id).first()
    if not assessment: raise HTTPException(404, "Assessment not found for this investigation")
    row = models.Dispute(id=new_id("dp"), investigation_id=inv_id, assessment_id=body.assessment_id,
        challenger=body.challenger, reason=body.reason, status="open")
    db.add(row); db.commit(); db.refresh(row)
    return {"id": row.id, "investigation_id": row.investigation_id, "assessment_id": row.assessment_id,
        "challenger": row.challenger, "reason": row.reason, "status": row.status, "resolver": row.resolver,
        "created_at": row.created_at, "resolved_at": row.resolved_at}


@router.get("/investigations/{inv_id}/report")
def get_report(inv_id: str, db: Session = Depends(get_db)):
    inv = _detail(db, inv_id)
    if not inv.assessments: raise HTTPException(404, "No assessment available; run the investigation first")
    return inv.assessments[-1].full_report or {}
