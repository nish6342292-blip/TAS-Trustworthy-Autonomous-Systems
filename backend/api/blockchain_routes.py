"""Blockchain status and transaction-building endpoints."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.database import get_db
from backend import models, schemas
from backend.services.blockchain import BlockchainService
from backend.services.evidence import new_id
from datetime import datetime, timezone

router = APIRouter()


@router.get("/status", response_model=schemas.BlockchainStatus)
async def blockchain_status(mainnet: bool = False):
    svc = BlockchainService(use_mainnet=mainnet)
    st = await svc.status()
    return schemas.BlockchainStatus(
        connected=st["connected"],
        network=st["network"],
        chain_id=st["chain_id"],
        rpc=st["rpc"],
        realm_path=st["realm_path"],
        message=st["message"],
    )


class RegisterPayload(BaseModel):
    investigation_id: str
    title: str
    description: str = ""
    category: str = "general"


@router.post("/register")
async def build_register_tx(body: RegisterPayload, db: Session = Depends(get_db)):
    """
    Return a wallet-callable transaction payload for RegisterInvestigation.
    Does NOT submit the transaction. Frontend/wallet must sign and broadcast.
    """
    inv = db.query(models.Investigation).filter_by(id=body.investigation_id).first()
    if not inv:
        raise HTTPException(404, "Investigation not found")

    svc = BlockchainService()
    payload = svc.build_register_investigation_call(
        title=body.title or inv.title,
        description=body.description or inv.description,
        category=body.category or inv.category,
    )
    return {
        "status": "ready_for_wallet",
        "message": "Sign and broadcast this call with Adena or gnokey. Success is only confirmed after network inclusion.",
        "payload": payload,
        "explorer_base": svc.explorer_url(),
    }


class ConfirmTx(BaseModel):
    investigation_id: str
    tx_hash: str
    on_chain_id: str | None = None
    network: str = "testnet"
    tx_type: str = "register"


@router.post("/confirm")
def confirm_transaction(body: ConfirmTx, db: Session = Depends(get_db)):
    """
    Record a transaction hash after the wallet reports success.
    Caller must supply the real tx_hash — we do not invent one.
    """
    if not body.tx_hash or len(body.tx_hash) < 8:
        raise HTTPException(400, "Valid tx_hash required")

    inv = db.query(models.Investigation).filter_by(id=body.investigation_id).first()
    if not inv:
        raise HTTPException(404, "Investigation not found")

    existing = db.query(models.BlockchainTransaction).filter_by(tx_hash=body.tx_hash).first()
    if existing:
        return {"status": "already_recorded", "tx_hash": body.tx_hash}

    tx = models.BlockchainTransaction(
        id=new_id("tx"),
        investigation_id=body.investigation_id,
        tx_hash=body.tx_hash,
        tx_type=body.tx_type,
        network=body.network,
        status="confirmed",
        confirmed_at=datetime.now(timezone.utc),
    )
    db.add(tx)
    inv.tx_hash = body.tx_hash
    if body.on_chain_id:
        inv.on_chain_id = body.on_chain_id
    db.commit()
    return {"status": "recorded", "tx_hash": body.tx_hash}


@router.get("/investigations/{inv_id}")
def on_chain_record(inv_id: str, db: Session = Depends(get_db)):
    inv = db.query(models.Investigation).filter_by(id=inv_id).first()
    if not inv:
        raise HTTPException(404, "Investigation not found")
    txs = db.query(models.BlockchainTransaction).filter_by(investigation_id=inv_id).all()
    return {
        "investigation_id": inv_id,
        "on_chain_id": inv.on_chain_id,
        "tx_hash": inv.tx_hash,
        "assessment_hash": inv.assessment_hash,
        "transactions": [
            {
                "tx_hash": t.tx_hash,
                "tx_type": t.tx_type,
                "network": t.network,
                "status": t.status,
                "confirmed_at": t.confirmed_at.isoformat() if t.confirmed_at else None,
            }
            for t in txs
        ],
        "disclaimer": "On-chain records prove submission and provenance, not the truth of underlying claims.",
    }
