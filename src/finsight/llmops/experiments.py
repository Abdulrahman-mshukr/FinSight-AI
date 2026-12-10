from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .contracts import ExperimentRecord
from .storage import LocalJsonlStore, JsonlStoreError
from .redaction import redact_metadata


class ExperimentTrackerError(ValueError):
    pass


class ExperimentTracker:
    """Local append-only experiment ledger storing metadata and hashes, never raw prompts."""

    def __init__(self, base_directory: str | Path, *, relative_path: str = "experiments/runs.jsonl") -> None:
        self.store = LocalJsonlStore(base_directory)
        self.relative_path = relative_path
        self.store.resolve(relative_path)

    def log(self, record: ExperimentRecord) -> str:
        params = redact_metadata(record.parameters)
        safe = record.model_copy(update={"parameters": params})
        try:
            rows = self.store.read(self.relative_path)
            if any(item.get("run_id") == safe.run_id for item in rows):
                raise ExperimentTrackerError("run_id already exists; experiment records are append-only")
            self.store.append(self.relative_path, safe)
        except JsonlStoreError as exc:
            raise ExperimentTrackerError("experiment record could not be persisted") from exc
        return self.record_hash(safe)

    def list_runs(self) -> list[dict[str, Any]]:
        try:
            return self.store.read(self.relative_path)
        except JsonlStoreError as exc:
            raise ExperimentTrackerError("experiment ledger could not be read") from exc

    @staticmethod
    def record_hash(record: ExperimentRecord) -> str:
        payload = json.dumps(record.model_dump(mode="json"), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()
