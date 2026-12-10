from __future__ import annotations

from pathlib import Path
from typing import Any

from .contracts import ReleaseArtifact, ReleaseEvent
from .storage import LocalJsonlStore, JsonlStoreError


class ReleaseManagerError(ValueError):
    pass


class ReleaseManager:
    """Append-only release lifecycle ledger. All activation requires explicit approval reference."""

    def __init__(self, base_directory: str | Path, *, relative_path: str = "releases/events.jsonl") -> None:
        self.store = LocalJsonlStore(base_directory)
        self.relative_path = relative_path

    def _events(self, release_id: str) -> list[dict[str, Any]]:
        return [row for row in self.store.read(self.relative_path) if row.get("release_id") == release_id]

    def _state(self, release_id: str) -> str:
        events = self._events(release_id)
        if not events:
            raise ReleaseManagerError("release not found")
        return str(events[-1]["event_type"])

    def register_candidate(self, artifact: ReleaseArtifact) -> ReleaseArtifact:
        if artifact.state != "draft":
            raise ReleaseManagerError("new candidate must start in draft state")
        if self._events(artifact.release_id):
            raise ReleaseManagerError("release_id already exists")
        self._append(ReleaseEvent(release_id=artifact.release_id, event_type="candidate_registered",
                                  note=f"{artifact.artifact_type}:{artifact.artifact_id}:{artifact.artifact_version}"))
        return artifact

    def mark_validated(self, release_id: str, *, passed: bool) -> None:
        if self._state(release_id) != "candidate_registered" or not passed:
            raise ReleaseManagerError("validation must pass after candidate registration")
        self._append(ReleaseEvent(release_id=release_id, event_type="validated", passed=True))

    def mark_evaluated(self, release_id: str, *, report_id: str, passed: bool) -> None:
        if self._state(release_id) != "validated" or not report_id.strip() or not passed:
            raise ReleaseManagerError("a passing evaluation report is required after validation")
        self._append(ReleaseEvent(release_id=release_id, event_type="evaluated", report_id=report_id, passed=True))

    def mark_security_reviewed(self, release_id: str, *, passed: bool) -> None:
        if self._state(release_id) != "evaluated" or not passed:
            raise ReleaseManagerError("security review must pass after evaluation")
        self._append(ReleaseEvent(release_id=release_id, event_type="security_reviewed", passed=True))

    def approve(self, release_id: str, *, approval_ref: str) -> None:
        if self._state(release_id) != "security_reviewed" or not approval_ref.strip():
            raise ReleaseManagerError("explicit human approval reference is required")
        self._append(ReleaseEvent(release_id=release_id, event_type="approved", approval_ref=approval_ref.strip()))

    def release(self, release_id: str) -> None:
        if self._state(release_id) != "approved":
            raise ReleaseManagerError("release requires validation, evaluation, security review and human approval")
        self._append(ReleaseEvent(release_id=release_id, event_type="released"))

    def rollback(self, release_id: str, *, target_release_id: str, approval_ref: str) -> None:
        if self._state(release_id) != "released":
            raise ReleaseManagerError("only a released artifact can be rolled back")
        if not target_release_id or target_release_id == release_id or not approval_ref.strip():
            raise ReleaseManagerError("rollback target and explicit approval reference are required")
        if self._state(target_release_id) not in {"released", "rolled_back"}:
            raise ReleaseManagerError("rollback target must be a previously released version")
        self._append(ReleaseEvent(release_id=release_id, event_type="rolled_back",
                                  rollback_target=target_release_id, approval_ref=approval_ref.strip()))

    def history(self, release_id: str) -> list[dict[str, Any]]:
        return self._events(release_id)

    def current_state(self, release_id: str) -> str:
        return self._state(release_id)

    def _append(self, event: ReleaseEvent) -> None:
        try:
            self.store.append(self.relative_path, event)
        except JsonlStoreError as exc:
            raise ReleaseManagerError("release event could not be recorded") from exc
