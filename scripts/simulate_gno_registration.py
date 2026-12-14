import argparse
import re
import subprocess
import sys
from urllib.parse import urlsplit

from backend.config import settings


def validate_inputs(evidence_id: str, fingerprint: str) -> None:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,99}", evidence_id):
        raise ValueError("Invalid evidence ID.")

    if not re.fullmatch(r"[0-9a-fA-F]{64}", fingerprint):
        raise ValueError("Fingerprint must be a 64-character SHA-256 hex digest.")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Safely simulate TAS evidence registration on a local Gno dev chain."
    )
    parser.add_argument("--evidence-id", required=True)
    parser.add_argument("--fingerprint", required=True)
    args = parser.parse_args()

    try:
        validate_inputs(args.evidence_id, args.fingerprint)

        rpc = urlsplit(
            settings.GNO_RPC if "://" in settings.GNO_RPC
            else "http://" + settings.GNO_RPC
        )

        if rpc.hostname not in ("127.0.0.1", "localhost", "::1"):
            raise ValueError("Safety check failed: RPC must be localhost.")

        if settings.GNO_CHAIN_ID != "dev":
            raise ValueError("Safety check failed: only the local dev chain is allowed.")

        if not settings.GNO_WALLET_NAME:
            raise ValueError("Gno wallet name is not configured.")

        command = [
            settings.GNO_BINARY,
            "maketx", "call",
            "-pkgpath", settings.GNO_PACKAGE_PATH,
            "-func", "Register",
            "-args", args.evidence_id,
            "-args", args.fingerprint.lower(),
            "-gas-wanted", str(settings.GNO_GAS_WANTED),
            "-gas-fee", settings.GNO_GAS_FEE,
            "-chainid", settings.GNO_CHAIN_ID,
            "-remote", rpc.netloc,
            "-broadcast=true",
            "-simulate=only",
            settings.GNO_WALLET_NAME,
        ]

        print("TAS Gno registration dry-run")
        print("Chain: local dev")
        print("Evidence ID:", args.evidence_id)
        print("Broadcasting: DISABLED")
        print("Enter your wallet password only in the local terminal if prompted.")
        print()

        result = subprocess.run(
            command,
            check=False,
            timeout=settings.GNO_TIMEOUT_SECONDS,
            shell=False,
        )

        if result.returncode != 0:
            print("Simulation failed. No transaction was submitted.")
            return result.returncode or 1

        print()
        print("Simulation completed. This script did not broadcast a transaction.")
        return 0

    except (ValueError, subprocess.TimeoutExpired, OSError) as error:
        print(f"Simulation error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
