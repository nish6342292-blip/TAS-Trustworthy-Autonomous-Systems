from __future__ import annotations

import asyncio
import re
from typing import Any

from backend.config import settings


def _run_qeval(expression: str) -> str:
    if not settings.GNO_RPC or not settings.GNO_PACKAGE_PATH:
        raise RuntimeError("Gno read-only registry is not configured.")
    command = [
        settings.GNO_BINARY, "query", "vm/qeval",
        "-data", expression, "-remote", settings.GNO_RPC,
    ]
    try:
        result = asyncio.run(_run_subprocess(command))
    except RuntimeError:
        raise
    if result.returncode != 0:
        raise RuntimeError("Gno registry query failed: " + result.stderr[-1000:])
    return result.stdout


async def _run_subprocess(command: list[str]) -> Any:
    process = await asyncio.create_subprocess_exec(
        *command,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout, stderr = await asyncio.wait_for(
            process.communicate(), timeout=settings.GNO_TIMEOUT_SECONDS
        )
    except TimeoutError:
        process.kill()
        await process.communicate()
        raise RuntimeError("Gno registry query timed out.")
    class Result:
        returncode = process.returncode
        stdout = stdout.decode("utf-8", errors="replace")
        stderr = stderr.decode("utf-8", errors="replace")
    return Result()


def _expression(function: str, *args: str) -> str:
    # Only allow fixed exported read functions and JSON-escaped string literals.
    import json
    if function not in {"Count", "Exists", "VerifyFingerprint"}:
        raise ValueError("Unsupported Gno registry query.")
    return settings.GNO_PACKAGE_PATH + "." + function + "(" + ",".join(
        json.dumps(arg, ensure_ascii=True) for arg in args
    ) + ")"


async def registry_count() -> dict[str, Any]:
    expression = _expression("Count")
    output = await _query(expression)
    match = re.search(r"data:\s*\((\d+) int\)", output)
    if not match:
        raise RuntimeError("Could not parse Gno registry count response.")
    return {"count": int(match.group(1)), "network": settings.GNO_CHAIN_ID,
            "package_path": settings.GNO_PACKAGE_PATH, "source": "gnokey_vm_qeval"}


async def registry_evidence(evidence_id: str) -> dict[str, Any]:
    if not evidence_id or len(evidence_id) > 128:
        raise ValueError("Evidence ID must contain 1–128 characters.")
    expression = _expression("Exists", evidence_id)
    output = await _query(expression)
    match = re.search(r"data:\s*\((true|false) bool\)", output)
    if not match:
        raise RuntimeError("Could not parse Gno Exists response.")
    return {"evidence_id": evidence_id, "exists_on_chain": match.group(1) == "true",
            "network": settings.GNO_CHAIN_ID, "package_path": settings.GNO_PACKAGE_PATH,
            "source": "gnokey_vm_qeval"}


async def registry_verify(evidence_id: str, fingerprint: str) -> dict[str, Any]:
    if not re.fullmatch(r"[0-9a-fA-F]{64}", fingerprint):
        raise ValueError("Fingerprint must be a 64-character SHA-256 hexadecimal digest.")
    expression = _expression("VerifyFingerprint", evidence_id, fingerprint)
    output = await _query(expression)
    match = re.search(r"data:\s*\((true|false) bool\)", output)
    if not match:
        raise RuntimeError("Could not parse Gno fingerprint verification response.")
    return {"evidence_id": evidence_id, "fingerprint_matches_on_chain": match.group(1) == "true",
            "network": settings.GNO_CHAIN_ID, "package_path": settings.GNO_PACKAGE_PATH,
            "source": "gnokey_vm_qeval"}


async def _query(expression: str) -> str:
    if not settings.GNO_RPC or not settings.GNO_PACKAGE_PATH:
        raise RuntimeError("Set GNO_RPC and GNO_PACKAGE_PATH to enable read-only Gno queries.")
    process = await asyncio.create_subprocess_exec(
        settings.GNO_BINARY, "query", "vm/qeval", "-data", expression,
        "-remote", settings.GNO_RPC,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout, stderr = await asyncio.wait_for(
            process.communicate(), timeout=settings.GNO_TIMEOUT_SECONDS
        )
    except asyncio.TimeoutError:
        process.kill()
        await process.communicate()
        raise RuntimeError("Gno registry query timed out.")
    if process.returncode:
        raise RuntimeError("Gno registry query failed: " + stderr.decode("utf-8", "replace")[-1000:])
    return stdout.decode("utf-8", "replace")
