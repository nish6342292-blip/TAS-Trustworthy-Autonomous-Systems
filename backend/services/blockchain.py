"""
Gno.land blockchain integration service.

Does NOT fake successful transactions. Records only real or explicitly local-simulated results.
"""
from __future__ import annotations
import logging
from typing import Any

import httpx

from backend.config import get_settings

logger = logging.getLogger("tas.blockchain")
settings = get_settings()


class BlockchainService:
    def __init__(self, use_mainnet: bool = False):
        self.use_mainnet = use_mainnet
        if use_mainnet:
            self.rpc = settings.gno_mainnet_rpc
            self.chain_id = settings.gno_mainnet_chain_id
        else:
            self.rpc = settings.gno_rpc
            self.chain_id = settings.gno_chain_id
        self.realm_path = settings.gno_realm_path

    async def status(self) -> dict[str, Any]:
        """Query node status. Returns connected=False on failure — never pretends success."""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                r = await client.get(f"{self.rpc}/status")
                if r.status_code == 200:
                    data = r.json()
                    return {
                        "connected": True,
                        "network": "mainnet" if self.use_mainnet else "testnet",
                        "chain_id": self.chain_id,
                        "rpc": self.rpc,
                        "realm_path": self.realm_path,
                        "node_info": data.get("result", {}).get("node_info", {}),
                        "message": "RPC reachable",
                    }
                return {
                    "connected": False,
                    "network": "mainnet" if self.use_mainnet else "testnet",
                    "chain_id": self.chain_id,
                    "rpc": self.rpc,
                    "realm_path": self.realm_path,
                    "message": f"RPC returned HTTP {r.status_code}",
                }
        except Exception as exc:
            logger.warning("Gno RPC unreachable: %s", exc)
            return {
                "connected": False,
                "network": "mainnet" if self.use_mainnet else "testnet",
                "chain_id": self.chain_id,
                "rpc": self.rpc,
                "realm_path": self.realm_path,
                "message": f"RPC unreachable: {exc}",
            }

    def build_register_investigation_call(
        self,
        title: str,
        description: str,
        category: str,
    ) -> dict:
        """
        Build the payload that a wallet (Adena / gnokey) would sign.
        Does not submit the transaction itself — the frontend/wallet does.
        """
        return {
            "type": "call",
            "pkg_path": self.realm_path,
            "func": "RegisterInvestigation",
            "args": [title, description, category],
            "chain_id": self.chain_id,
            "rpc": self.rpc,
            "gas_fee": "1000000ugnot",
            "gas_wanted": "5000000",
        }

    def build_register_evidence_call(
        self,
        investigation_id: str,
        source_ref: str,
        content_hash: str,
        evidence_type: str,
    ) -> dict:
        return {
            "type": "call",
            "pkg_path": self.realm_path,
            "func": "RegisterEvidence",
            "args": [investigation_id, source_ref, content_hash, evidence_type],
            "chain_id": self.chain_id,
            "rpc": self.rpc,
            "gas_fee": "1000000ugnot",
            "gas_wanted": "5000000",
        }

    def build_submit_assessment_call(
        self,
        investigation_id: str,
        report_hash: str,
        summary: str,
        confidence: int,
    ) -> dict:
        return {
            "type": "call",
            "pkg_path": self.realm_path,
            "func": "SubmitAssessment",
            "args": [investigation_id, report_hash, summary, str(confidence)],
            "chain_id": self.chain_id,
            "rpc": self.rpc,
            "gas_fee": "1000000ugnot",
            "gas_wanted": "5000000",
        }

    def build_verification_call(
        self,
        investigation_id: str,
        assessment_id: str,
        verdict: str,
        comment: str,
    ) -> dict:
        return {
            "type": "call",
            "pkg_path": self.realm_path,
            "func": "SubmitVerification",
            "args": [investigation_id, assessment_id, verdict, comment],
            "chain_id": self.chain_id,
            "rpc": self.rpc,
            "gas_fee": "1000000ugnot",
            "gas_wanted": "5000000",
        }

    def explorer_url(self, path: str = "") -> str:
        base = "https://gno.land" if self.use_mainnet else "https://onyx.testnets.gno.land"
        return f"{base}/{self.realm_path}/{path}".rstrip("/")
