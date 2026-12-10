from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class ImmutableArchiveError(RuntimeError):
    """Raised when a content-addressed provider archive conflicts with existing evidence."""


def _write_exclusive_or_verify(path: Path, content: bytes, expected_sha256: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("xb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
    except FileExistsError:
        existing = hashlib.sha256(path.read_bytes()).hexdigest()
        if existing != expected_sha256:
            raise ImmutableArchiveError(f"Existing content-addressed archive differs: {path}")


def archive_provider_response(
    project_root: Path,
    source_id: str,
    endpoint_key: str,
    source_uri: str,
    raw_bytes: bytes,
    *,
    collected_at: datetime | None = None,
) -> dict[str, Any]:
    """Store exact provider response bytes immutably, with an adjacent SHA-256 manifest.

    Paths are content-addressed. Replaying an identical response verifies existing bytes
    and reuses the original manifest, so its collection timestamp is never rewritten.
    This function performs no network access.
    """
    if not raw_bytes:
        raise ValueError("raw provider response cannot be empty")
    if not source_id or any(ch not in "abcdefghijklmnopqrstuvwxyz0123456789._-" for ch in source_id):
        raise ValueError("source_id must be a lowercase safe identifier")
    if not endpoint_key or any(ch not in "abcdefghijklmnopqrstuvwxyz0123456789-_" for ch in endpoint_key):
        raise ValueError("endpoint_key must be a lowercase safe identifier")
    root = Path(project_root).resolve()
    digest = hashlib.sha256(raw_bytes).hexdigest()
    relative = Path("data") / "raw" / source_id / "provider" / endpoint_key / f"{digest}.json"
    target = root / relative
    _write_exclusive_or_verify(target, raw_bytes, digest)

    manifest_relative = Path("data") / "manifests" / source_id / "provider" / endpoint_key / f"{digest}.json"
    manifest_path = root / manifest_relative
    expected_static = {
        "schema_version": 1,
        "source_id": source_id,
        "endpoint_key": endpoint_key,
        "source_uri": source_uri,
        "raw_relative_path": relative.as_posix(),
        "raw_sha256": digest,
        "raw_size_bytes": len(raw_bytes),
        "immutable": True,
    }
    if manifest_path.exists():
        try:
            existing = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ImmutableArchiveError(f"Existing provider manifest is unreadable: {manifest_path}") from exc
        if not isinstance(existing, dict) or any(existing.get(key) != value for key, value in expected_static.items()):
            raise ImmutableArchiveError(f"Existing provider manifest conflicts with this response: {manifest_path}")
        if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            raise ImmutableArchiveError(f"Archived provider bytes failed hash verification: {target}")
        return {**existing, "manifest_relative_path": manifest_relative.as_posix()}

    observed = collected_at or datetime.now(timezone.utc)
    if observed.tzinfo is None:
        raise ValueError("collected_at must be timezone-aware")
    metadata = {
        **expected_static,
        "collected_at": observed.astimezone(timezone.utc).isoformat(),
    }
    manifest_bytes = (json.dumps(metadata, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
    manifest_digest = hashlib.sha256(manifest_bytes).hexdigest()
    try:
        _write_exclusive_or_verify(manifest_path, manifest_bytes, manifest_digest)
    except ImmutableArchiveError:
        # A concurrent identical request may have published the manifest first.
        try:
            existing = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ImmutableArchiveError(f"Concurrent provider manifest is unreadable: {manifest_path}") from exc
        if not isinstance(existing, dict) or any(existing.get(key) != value for key, value in expected_static.items()):
            raise
        metadata = existing

    return {**metadata, "manifest_relative_path": manifest_relative.as_posix()}
