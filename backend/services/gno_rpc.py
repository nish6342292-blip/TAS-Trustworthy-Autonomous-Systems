from __future__ import annotations

import re
from typing import Any

import httpx

from backend.config import settings


async def read_gno_node_status() -> dict[str, Any]:
    rpc = settings.GNO_RPC.rstrip("/")
    if not rpc or rpc.startswith("http://127.0.0.1") and not settings.GNO_ENABLED:
        return {
            "configured": False,
            "reachable": False,
            "chain_id": None,
            "expected_chain_id": settings.GNO_CHAIN_ID,
            "matches_expected_chain": False,
            "message": "Gno RPC is not configured for a live network.",
        }
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(8.0, connect=4.0), trust_env=False) as client:
            response = await client.get(f"{rpc}/status")
            response.raise_for_status()
            payload = response.json()
        result = payload.get("result", {})
        node = result.get("node_info", {})
        sync = result.get("sync_info", {})
        chain_id = node.get("network")
        return {
            "configured": True,
            "reachable": True,
            "chain_id": chain_id,
            "expected_chain_id": settings.GNO_CHAIN_ID,
            "matches_expected_chain": bool(chain_id and settings.GNO_CHAIN_ID and chain_id == settings.GNO_CHAIN_ID),
            "latest_block_height": sync.get("latest_block_height"),
            "catching_up": sync.get("catching_up"),
            "message": "RPC node responded. This does not prove a TAS realm is deployed.",
        }
    except (httpx.HTTPError, ValueError, TypeError, KeyError) as exc:
        return {
            "configured": True,
            "reachable": False,
            "chain_id": None,
            "expected_chain_id": settings.GNO_CHAIN_ID,
            "matches_expected_chain": False,
            "message": f"RPC status unavailable: {type(exc).__name__}",
        }


async def inspect_gno_transaction(tx_hash: str) -> dict[str, Any]:
    normalized = tx_hash.removeprefix("0x").upper()
    if not re.fullmatch(r"[0-9A-F]{64}", normalized):
        raise ValueError("Transaction hash must contain exactly 64 hexadecimal characters.")
    rpc = settings.GNO_RPC.rstrip("/")
    if not rpc:
        return {"found": False, "confirmed": False, "message": "Gno RPC is not configured."}
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(10.0, connect=4.0), trust_env=False) as client:
            response = await client.get(
                f"{rpc}/tx",
                params={"hash": "0x" + normalized, "prove": "true"},
            )
            if response.status_code == 404:
                return {"found": False, "confirmed": False, "message": "Transaction was not found by this RPC."}
            response.raise_for_status()
            payload = response.json()
        result = payload.get("result", {})
        tx_result = result.get("tx_result", {})
        height = int(result.get("height") or 0)
        code = int(tx_result.get("code") or 0)
        found = bool(result.get("hash") or result.get("tx"))
        confirmed = found and height > 0 and code == 0
        return {
            "found": found,
            "confirmed": confirmed,
            "height": height or None,
            "code": code if found else None,
            "hash": result.get("hash") or ("0x" + normalized if found else None),
            "chain_record_verified": False,
            "message": (
                "Transaction inclusion was returned by the RPC. The TAS realm record and fingerprint still require an independent realm query."
                if confirmed else "Transaction is not confirmed successfully by this RPC response."
            ),
        }
    except (httpx.HTTPError, ValueError, TypeError, KeyError) as exc:
        return {
            "found": False,
            "confirmed": False,
            "chain_record_verified": False,
            "message": f"Transaction query unavailable: {type(exc).__name__}",
        }
