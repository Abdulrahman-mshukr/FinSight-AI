from __future__ import annotations

import re
import math
from collections.abc import Mapping, Sequence
from typing import Any

REDACTED = "[REDACTED]"
MAX_STRING_LENGTH = 2000
_SENSITIVE_KEY_PARTS = (
    "password", "passwd", "secret", "api_key", "apikey", "authorization",
    "access_token", "refresh_token", "private_key", "client_secret",
    "account_number", "bank_account", "portfolio", "position", "holding", "client",
    "raw_prompt", "raw_response", "full_prompt", "full_response", "prompt", "question",
    "response", "answer", "document_text", "chunk_text", "statement_data", "query",
    "request_body", "response_body", "content", "ssn", "national_id",
)
_PATTERNS = (
    re.compile(r"(?i)(\b(?:api[_-]?key|password|passwd|secret|client[_-]?secret)\b\s*[:=]\s*)([^\s,;]+)"),
    re.compile(r"(?i)(\bauthorization\s*:\s*bearer\s+)([A-Za-z0-9._~+/-]+=*)"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bsk-[A-Za-z0-9]{16,}\b"),
)


def is_sensitive_key(key: str) -> bool:
    normalised = key.strip().lower().replace("-", "_")
    return any(part in normalised for part in _SENSITIVE_KEY_PARTS)


def redact_text(value: str, *, max_length: int = MAX_STRING_LENGTH) -> str:
    result = value
    for index, pattern in enumerate(_PATTERNS):
        if index in (0, 1):
            result = pattern.sub(lambda match: match.group(1) + REDACTED, result)
        else:
            result = pattern.sub(REDACTED, result)
    if len(result) > max_length:
        result = result[:max_length] + "…[TRUNCATED]"
    return result


def redact_value(value: Any, *, max_depth: int = 8, _depth: int = 0) -> Any:
    if _depth > max_depth:
        return "[MAX_DEPTH]"
    if isinstance(value, Mapping):
        result: dict[str, Any] = {}
        for key, item in value.items():
            name = str(key)
            result[name] = REDACTED if is_sensitive_key(name) else redact_value(item, max_depth=max_depth, _depth=_depth + 1)
        return result
    if isinstance(value, (list, tuple)):
        return [redact_value(item, max_depth=max_depth, _depth=_depth + 1) for item in value[:500]]
    if isinstance(value, str):
        return redact_text(value)
    if value is None or isinstance(value, (bool, int)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("monitoring metadata must not contain non-finite numbers")
        return value
    return f"[UNSUPPORTED:{type(value).__name__}]"


def scan_for_secrets(value: str) -> int:
    matches = 0
    for index, pattern in enumerate(_PATTERNS):
        matches += len(pattern.findall(value))
    return matches
