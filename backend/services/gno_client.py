import json
import re
import subprocess
from typing import Any

from backend.config import settings


class GnoClientError(RuntimeError):
    """Raised when a Gno CLI operation fails."""


class GnoClient:
    def __init__(self):
        self.binary = settings.GNO_BINARY
        self.rpc = self._normalize_rpc(settings.GNO_RPC)
        self.package_path = settings.GNO_PACKAGE_PATH
        self.wallet_name = settings.GNO_WALLET_NAME
        self.chain_id = settings.GNO_CHAIN_ID
        self.timeout = settings.GNO_TIMEOUT_SECONDS

    @staticmethod
    def _normalize_rpc(value: str) -> str:
        value = value.strip()
        for prefix in ("http://", "https://", "tcp://"):
            if value.startswith(prefix):
                value = value[len(prefix):]
                break
        if not value or "/" in value:
            raise ValueError("Invalid Gno RPC address.")
        return value

    @staticmethod
    def _validate_evidence_id(evidence_id: str) -> str:
        if not isinstance(evidence_id, str):
            raise ValueError("Evidence ID must be a string.")
        evidence_id = evidence_id.strip()
        if not evidence_id or len(evidence_id) > 100:
            raise ValueError("Evidence ID must contain 1-100 characters.")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]*", evidence_id):
            raise ValueError("Evidence ID contains unsupported characters.")
        return evidence_id

    @staticmethod
    def _validate_fingerprint(fingerprint: str) -> str:
        if not isinstance(fingerprint, str):
            raise ValueError("Fingerprint must be a string.")
        fingerprint = fingerprint.strip().lower()
        if not re.fullmatch(r"[0-9a-f]{64}", fingerprint):
            raise ValueError("Fingerprint must be a valid SHA-256 hex digest.")
        return fingerprint

    def _run(self, args: list[str]) -> str:
        try:
            result = subprocess.run(
                [self.binary, *args],
                capture_output=True,
                text=True,
                timeout=self.timeout,
                check=False,
                shell=False,
            )
        except subprocess.TimeoutExpired:
            raise GnoClientError("Gno CLI operation timed out.") from None
        except OSError:
            raise GnoClientError("Unable to start the Gno CLI.") from None

        if result.returncode != 0:
            raise GnoClientError(
                "Gno CLI operation failed. Check node connectivity and configuration."
            )

        return result.stdout.strip()

    def _query(self, expression: str) -> Any:
        output = self._run([
            "query",
            "vm/qeval_json",
            "--data",
            expression,
            "--remote",
            self.rpc,
        ])

        # gnokey prints: height: N / data: {...}
        match = re.search(r"(?:^|\n)data:\s*(\{.*\})\s*$", output, re.DOTALL)
        if not match:
            raise GnoClientError("Gno response is missing its data payload.")

        try:
            payload = json.loads(match.group(1))
        except json.JSONDecodeError:
            raise GnoClientError("Gno returned invalid JSON.") from None

        if not isinstance(payload, dict):
            raise GnoClientError("Gno returned an unexpected response.")

        values = payload.get("results")
        if not isinstance(values, list) or not values:
            raise GnoClientError("Gno returned no query results.")

        return values[0]

    def _typed_value(self, expression: str) -> Any:
        item = self._query(expression)

        if not isinstance(item, dict):
            raise GnoClientError("Gno returned an invalid typed value.")

        value = item.get("V")
        if isinstance(value, dict):
            return value.get("value")

        type_info = item.get("T")
        if isinstance(type_info, dict):
            type_name = type_info.get("value")

            # Gno omits V for zero-value primitive integers.
            if type_name in ("32", "64"):
                return 0

            if type_name == "4":
                return False

            if type_name == "2":
                return ""

        raise GnoClientError("Gno response contains an unsupported zero value.")

    def is_registered(self, evidence_id: str) -> bool:
        evidence_id = self._validate_evidence_id(evidence_id)
        expression = f'{self.package_path}.Exists("{evidence_id}")'
        value = self._typed_value(expression)

        if not isinstance(value, bool):
            raise GnoClientError("Gno returned an invalid boolean result.")

        return value

    def verify_fingerprint(self, evidence_id: str, fingerprint: str) -> bool:
        evidence_id = self._validate_evidence_id(evidence_id)
        fingerprint = self._validate_fingerprint(fingerprint)

        expression = (
            f'{self.package_path}.VerifyFingerprint('
            f'"{evidence_id}","{fingerprint}")'
        )
        value = self._typed_value(expression)

        if not isinstance(value, bool):
            raise GnoClientError("Gno returned an invalid verification result.")

        return value


gno_client = GnoClient()
