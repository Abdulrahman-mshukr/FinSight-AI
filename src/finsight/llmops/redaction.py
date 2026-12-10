from __future__ import annotations

from typing import Any
import re
import math

_REDACTED = "[REDACTED]"
_SENSITIVE_EXACT = {
    "prompt", "raw_prompt", "full_prompt", "prompt_text", "question", "answer", "response",
    "raw_response", "full_response", "response_text", "content", "document_text", "chunk_text",
    "request_body", "response_body", "chain_of_thought", "reasoning", "portfolio", "position",
    "holding", "account_number", "bank_account", "client", "client_name", "portfolio_value",
}
_SENSITIVE_PARTS = ("password", "passwd", "secret", "api_key", "apikey", "private_key", "access_token", "refresh_token")
_PATTERNS = (
    re.compile(r"(?i)(\b(?:api[_-]?key|password|passwd|secret|client[_-]?secret)\b\s*[:=]\s*)([^\s,;]+)"),
    re.compile(r"(?i)(\bauthorization\s*:\s*bearer\s+)([A-Za-z0-9._~+/-]+=*)"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bsk-[A-Za-z0-9]{16,}\b"),
)


def redact_metadata(value: Any, *, max_depth: int = 8, _depth: int = 0) -> Any:
    if _depth > max_depth:
        return "[MAX_DEPTH]"
    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            name = str(key)
            normal = name.lower().replace("-", "_")
            sensitive = normal in _SENSITIVE_EXACT or any(part in normal for part in _SENSITIVE_PARTS)
            result[name] = _REDACTED if sensitive else redact_metadata(item, max_depth=max_depth, _depth=_depth + 1)
        return result
    if isinstance(value, (list, tuple)):
        return [redact_metadata(item, max_depth=max_depth, _depth=_depth + 1) for item in value[:500]]
    if isinstance(value, str):
        result = value
        for index, pattern in enumerate(_PATTERNS):
            if index < 2:
                result = pattern.sub(lambda m: m.group(1) + _REDACTED, result)
            else:
                result = pattern.sub(_REDACTED, result)
        return result[:2000] + ("…[TRUNCATED]" if len(result) > 2000 else "")
    if value is None or isinstance(value, (bool, int)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("metadata may not contain non-finite numbers")
        return value
    return f"[UNSUPPORTED:{type(value).__name__}]"
