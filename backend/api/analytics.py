"""Analytics and overview endpoints."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database import get_db
from backend import models, schemas
from backend.config import get_settings
from backend.services.blockchain import BlockchainService

router = APIRouter()
settings = get_settings()


@router.get("/analytics/overview", response_model=schemas.AnalyticsOverview)
async def overview(db: Session = Depends(get_db)):
    total_inv = db.query(models.Investigation).count()
    open_inv = db.query(models.Investigation).filter_by(status="open").count()
    verified = db.query(models.Investigation).filter(
        models.Investigation.status.in_(["verified", "resolved"])
    ).count()

    bc = BlockchainService()
    st = await bc.status()

    return schemas.AnalyticsOverview(
        total_investigations=total_inv,
        total_evidence=db.query(models.Evidence).count(),
        total_claims=db.query(models.Claim).count(),
        total_contradictions=db.query(models.Contradiction).count(),
        total_verifications=db.query(models.Verification).count(),
        total_disputes=db.query(models.Dispute).count(),
        open_investigations=open_inv,
        verified_investigations=verified,
        blockchain_connected=st["connected"],
        network=st["network"],
        realm_path=settings.gno_realm_path,
    )
