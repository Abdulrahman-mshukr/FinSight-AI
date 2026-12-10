from __future__ import annotations

import hashlib
import json
import os
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_ALLOWED_TRANSITIONS = {
    "queued": {"running", "blocked"},
    "running": {"running", "completed", "failed", "blocked"},
    "failed": {"queued"},
    "blocked": {"queued"},
    "completed": set(),
}


def _canonical_bytes(value: dict[str, Any]) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


@dataclass
class IngestionJob:
    source_id: str
    file_sha256: str
    job_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    status: str = "queued"
    attempt_count: int = 0
    checkpoint: dict[str, Any] = field(default_factory=dict)
    rows_seen: int = 0
    rows_accepted: int = 0
    rows_rejected: int = 0
    error_code: str | None = None
    error_message: str | None = None

    def transition(self, status: str, **changes: Any) -> None:
        if status not in _ALLOWED_TRANSITIONS.get(self.status, set()):
            raise ValueError(f"Invalid ingestion job transition: {self.status} -> {status}")
        for key, value in changes.items():
            if not hasattr(self, key):
                raise ValueError(f"Unknown ingestion job field: {key}")
            setattr(self, key, value)
        self.status = status
        if status == "running":
            self.attempt_count += 1
        if status == "completed":
            if self.rows_accepted + self.rows_rejected != self.rows_seen:
                raise ValueError("Completed job counts do not reconcile")
            self.error_code = None
            self.error_message = None

    @classmethod
    def from_snapshot(cls, value: dict[str, Any]) -> "IngestionJob":
        fields = {key: value[key] for key in (
            "source_id", "file_sha256", "job_id", "status", "attempt_count", "checkpoint",
            "rows_seen", "rows_accepted", "rows_rejected", "error_code", "error_message",
        ) if key in value}
        return cls(**fields)

    def snapshot(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id, "source_id": self.source_id, "file_sha256": self.file_sha256,
            "status": self.status, "attempt_count": self.attempt_count,
            "checkpoint": self.checkpoint, "rows_seen": self.rows_seen,
            "rows_accepted": self.rows_accepted, "rows_rejected": self.rows_rejected,
            "error_code": self.error_code, "error_message": self.error_message,
        }


class JobJournal:
    """Append-only JSONL job event journal with a SHA-256 event chain."""

    def __init__(self, project_root: Path, source_id: str, job_id: str):
        self.path = Path(project_root) / "data" / "jobs" / source_id / f"{job_id}.jsonl"

    def read_events(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        events: list[dict[str, Any]] = []
        previous_hash = "0" * 64
        with self.path.open("r", encoding="utf-8") as stream:
            for line_number, line in enumerate(stream, start=1):
                try:
                    value = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"Corrupt job journal at line {line_number}") from exc
                if not isinstance(value, dict):
                    raise ValueError(f"Invalid job journal event at line {line_number}")
                actual_previous = value.pop("previous_event_sha256", None)
                actual_hash = value.pop("event_sha256", None)
                if actual_previous != previous_hash:
                    raise ValueError(f"Job journal hash-chain predecessor mismatch at line {line_number}")
                expected_hash = hashlib.sha256(_canonical_bytes(value)).hexdigest()
                if actual_hash != expected_hash:
                    raise ValueError(f"Job journal event SHA-256 mismatch at line {line_number}")
                value["previous_event_sha256"] = actual_previous
                value["event_sha256"] = actual_hash
                previous_hash = actual_hash
                events.append(value)
        return events

    def append(self, job: IngestionJob, event: str) -> None:
        existing = self.read_events()
        previous_hash = existing[-1]["event_sha256"] if existing else "0" * 64
        payload = {
            "event": event,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "job": job.snapshot(),
        }
        event_hash = hashlib.sha256(_canonical_bytes(payload)).hexdigest()
        payload["previous_event_sha256"] = previous_hash
        payload["event_sha256"] = event_hash
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8", newline="\n") as stream:
            stream.write(json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
