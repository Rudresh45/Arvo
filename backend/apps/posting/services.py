# services.py - Provides canonical Decimal payload hashing and idempotency hash matching.
import hashlib
import json
from decimal import Decimal
from typing import Any
from uuid import UUID

from common.api.errors import ConflictError


def _normalize(value: Any) -> Any:
    if isinstance(value, float):
        raise TypeError("float is forbidden in idempotent financial payloads")
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise ValueError("Decimal must be finite")
        if value == 0:
            return "0"
        exp = value.as_tuple().exponent
        if abs(value.adjusted()) > 100 or (isinstance(exp, int) and abs(exp) > 100):
            raise ValueError("Decimal exponent out of supported range")
        formatted = format(value, "f")
        return formatted.rstrip("0").rstrip(".") if "." in formatted else formatted
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, dict):
        for k in value:
            if not isinstance(k, str):
                raise TypeError("dict keys must be strings")
        return {k: _normalize(value[k]) for k in sorted(value)}
    if isinstance(value, (list, tuple)):
        return [_normalize(item) for item in value]
    return value


def hash_command_payload(payload: dict[str, Any]) -> str:
    canonical = json.dumps(_normalize(payload), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def verify_idempotency_hash(stored_hash: str, incoming_hash: str) -> None:
    if stored_hash != incoming_hash:
        raise ConflictError("Idempotency key reused with a different payload.")
