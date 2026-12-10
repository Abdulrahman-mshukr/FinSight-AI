from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any, Iterable


class JsonlStoreError(ValueError):
    """Invalid or unsafe local append-only store operation."""


class LocalJsonlStore:
    """Append-only JSONL store with path traversal protection and strict JSON."""

    def __init__(self, base_directory: str | Path) -> None:
        self.base_directory = Path(base_directory).resolve()
        self.base_directory.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def resolve(self, relative_path: str) -> Path:
        if not isinstance(relative_path, str) or not relative_path.strip():
            raise JsonlStoreError("relative path must be a non-empty string")
        candidate = Path(relative_path)
        if candidate.is_absolute() or ".." in candidate.parts:
            raise JsonlStoreError("path traversal and absolute paths are prohibited")
        target = (self.base_directory / candidate).resolve()
        try:
            target.relative_to(self.base_directory)
        except ValueError as exc:
            raise JsonlStoreError("target path escapes configured store root") from exc
        return target

    def append(self, relative_path: str, record: Any) -> Path:
        target = self.resolve(relative_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        if hasattr(record, "model_dump"):
            payload = record.model_dump(mode="json")
        elif isinstance(record, dict):
            payload = record
        else:
            raise JsonlStoreError("record must be a mapping or Pydantic model")
        try:
            line = json.dumps(payload, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",", ":"))
        except (TypeError, ValueError) as exc:
            raise JsonlStoreError("record is not strict JSON serialisable") from exc
        with self._lock:
            with target.open("a", encoding="utf-8", newline="\n") as handle:
                handle.write(line + "\n")
                handle.flush()
        return target

    def read(self, relative_path: str) -> list[dict[str, Any]]:
        target = self.resolve(relative_path)
        if not target.exists():
            return []
        rows: list[dict[str, Any]] = []
        with target.open("r", encoding="utf-8") as handle:
            for line_no, line in enumerate(handle, 1):
                if not line.strip():
                    continue
                try:
                    value = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise JsonlStoreError(f"invalid JSONL record at line {line_no}") from exc
                if not isinstance(value, dict):
                    raise JsonlStoreError(f"JSONL record at line {line_no} must be an object")
                rows.append(value)
        return rows
