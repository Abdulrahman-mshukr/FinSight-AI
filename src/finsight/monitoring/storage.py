from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Iterable

from .events import MonitoringEvent


class LocalEventStoreError(ValueError):
    pass


class LocalJsonlEventStore:
    """Append-only local JSONL storage; the caller chooses the local root explicitly."""

    def __init__(self, base_directory: str | Path) -> None:
        self.base_directory = Path(base_directory).resolve()
        self.base_directory.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def _resolve(self, relative_path: str) -> Path:
        candidate = Path(relative_path)
        if candidate.is_absolute() or ".." in candidate.parts or not relative_path.strip():
            raise LocalEventStoreError("event log path must be a non-empty relative path without traversal")
        target = (self.base_directory / candidate).resolve()
        try:
            target.relative_to(self.base_directory)
        except ValueError as exc:
            raise LocalEventStoreError("event log path escapes the configured base directory") from exc
        return target

    def append(self, relative_path: str, event: MonitoringEvent) -> Path:
        target = self._resolve(relative_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(event.model_dump(mode="json"), ensure_ascii=False, sort_keys=True, allow_nan=False)
        with self._lock:
            with target.open("a", encoding="utf-8", newline="\n") as handle:
                handle.write(line + "\n")
                handle.flush()
        return target

    def read(self, relative_path: str) -> list[MonitoringEvent]:
        target = self._resolve(relative_path)
        if not target.is_file():
            return []
        result: list[MonitoringEvent] = []
        with target.open("r", encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, start=1):
                if not line.strip():
                    continue
                try:
                    result.append(MonitoringEvent.model_validate_json(line))
                except Exception as exc:
                    raise LocalEventStoreError(f"invalid event record at line {line_number}") from exc
        return result
