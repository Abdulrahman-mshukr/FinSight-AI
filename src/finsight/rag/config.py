from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class RagConfigError(ValueError):
    pass


def load_rag_policy(project_root: str | Path) -> dict[str, Any]:
    path = Path(project_root) / "config" / "rag" / "rag_policy.json"
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RagConfigError(f"Cannot load RAG policy: {type(exc).__name__}") from exc
    if not isinstance(payload, dict) or payload.get("schema_version") != 1:
        raise RagConfigError("Unsupported RAG policy schema")
    limits = payload.get("limits", {})
    if not isinstance(limits, dict) or int(limits.get("max_file_bytes", 0)) <= 0:
        raise RagConfigError("RAG policy has invalid file-size limits")
    return payload
