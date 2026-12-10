from __future__ import annotations

import csv
import hashlib
import json
import os
import shutil
import tempfile
import uuid
from pathlib import Path
from typing import Any, BinaryIO, Iterable

from .jobs import IngestionJob, JobJournal
from .quality import REQUIRED_COLUMNS, json_line, normalize_record
from .source_registry import INGESTION_ACTIONS, SourceRegistryError, load_source_card


class IngestionError(RuntimeError):
    """Raised when a file cannot be safely ingested."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _hash_stream_copy(source: BinaryIO, destination: Path) -> tuple[str, int]:
    digest = hashlib.sha256()
    copied = 0
    with destination.open("xb") as output:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
            output.write(block)
            copied += len(block)
        output.flush()
        os.fsync(output.fileno())
    return digest.hexdigest(), copied


def _path_inside(root: Path, relative: Path) -> Path:
    resolved_root = root.resolve()
    target = (resolved_root / relative).resolve()
    try:
        target.relative_to(resolved_root)
    except ValueError as exc:
        raise IngestionError(f"Artifact path escapes project root: {relative}") from exc
    return target


def _relative_posix(path: Path) -> str:
    return path.as_posix()


def _manifest_expected_paths(source_id: str, file_sha: str) -> dict[str, str]:
    return {
        "raw": f"data/raw/{source_id}/{file_sha}.csv",
        "staging": f"data/staging/{source_id}/{file_sha}.jsonl",
        "processed": f"data/processed/{source_id}/{file_sha}.jsonl",
        "quarantine": f"data/quarantine/{source_id}/{file_sha}.jsonl",
    }


def _verify_completed_manifest(
    manifest_path: Path,
    project_root: Path,
    source_card: Any,
    file_sha: str,
    input_size: int,
) -> dict[str, Any]:
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise IngestionError(
            f"Existing manifest is unreadable; refusing to overwrite: {manifest_path}"
        ) from exc

    source_id = source_card.source_id
    expected_paths = _manifest_expected_paths(source_id, file_sha)
    required_top_level = {
        "schema_version", "status", "source_id", "source_rights_status", "run_id",
        "input_filename", "input_sha256", "input_size_bytes", "rows_seen",
        "rows_accepted", "rows_rejected", "artifact_paths", "artifact_sha256",
        "idempotent_replay",
    }
    if not isinstance(manifest, dict) or not required_top_level.issubset(manifest):
        raise IngestionError(
            f"Existing manifest is incomplete; refusing to overwrite: {manifest_path}"
        )
    if (
        manifest.get("schema_version") != 1
        or manifest.get("status") != "completed"
        or manifest.get("source_id") != source_id
        or manifest.get("source_rights_status") != "approved"
        or manifest.get("source_approved_by") != source_card.approved_by
        or manifest.get("source_approval_reference") != source_card.approval_reference
        or manifest.get("source_permitted_actions") != list(source_card.permitted_actions)
        or manifest.get("source_allowed_use") != source_card.allowed_use
        or manifest.get("source_attribution") != source_card.attribution
        or manifest.get("source_license_or_terms") != source_card.license_or_terms
        or manifest.get("source_url") != source_card.source_url
        or manifest.get("source_retrieval_method") != source_card.retrieval_method
        or manifest.get("input_sha256") != file_sha
        or manifest.get("input_size_bytes") != input_size
        or manifest.get("run_id") != file_sha
        or manifest.get("artifact_paths") != expected_paths
    ):
        raise IngestionError(
            f"Existing manifest does not match this input or its expected paths; refusing to overwrite: {manifest_path}"
        )

    rows_seen = manifest.get("rows_seen")
    rows_accepted = manifest.get("rows_accepted")
    rows_rejected = manifest.get("rows_rejected")
    if (
        not all(isinstance(value, int) and value >= 0 for value in (rows_seen, rows_accepted, rows_rejected))
        or rows_seen <= 0
        or rows_accepted + rows_rejected != rows_seen
    ):
        raise IngestionError(f"Existing manifest has inconsistent row counts: {manifest_path}")

    artifact_hashes = manifest.get("artifact_sha256")
    if not isinstance(artifact_hashes, dict) or set(artifact_hashes) != set(expected_paths.values()):
        raise IngestionError(f"Existing manifest has an incomplete artifact hash map: {manifest_path}")

    for kind, relative in expected_paths.items():
        artifact = _path_inside(project_root, Path(relative))
        expected_hash = artifact_hashes.get(relative)
        if not isinstance(expected_hash, str) or len(expected_hash) != 64:
            raise IngestionError(f"Existing manifest has an invalid hash for {relative}")
        if not artifact.is_file() or sha256_file(artifact) != expected_hash:
            raise IngestionError(f"Existing run artifact is missing or has changed: {artifact}")
        if kind == "raw" and expected_hash != file_sha:
            raise IngestionError("Existing raw archive hash does not match the input SHA-256")

    manifest["idempotent_replay"] = True
    return manifest


def _promote_exclusive(staged_path: Path, destination: Path, created_paths: list[Path]) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        with staged_path.open("rb") as source, destination.open("xb") as target:
            created_paths.append(destination)
            shutil.copyfileobj(source, target, length=1024 * 1024)
            target.flush()
            os.fsync(target.fileno())
    except FileExistsError as exc:
        raise IngestionError(
            f"Output path already exists; refusing to overwrite: {destination}"
        ) from exc


def _write_jsonl(stream: Any, value: dict[str, Any]) -> None:
    stream.write(json_line(value))
    stream.write("\n")


def _ingest_csv_impl(
    input_path: Path,
    project_root: Path,
    source_id: str,
    max_file_bytes: int = 50 * 1024 * 1024,
    required_actions: Iterable[str] | None = None,
) -> dict[str, Any]:
    input_path = input_path.resolve()
    project_root = project_root.resolve()

    if not input_path.is_file():
        raise IngestionError(f"Input CSV does not exist: {input_path}")
    if not isinstance(max_file_bytes, int) or max_file_bytes <= 0:
        raise IngestionError("max_file_bytes must be a positive integer")

    initial_stat = input_path.stat()
    if initial_stat.st_size <= 0 or initial_stat.st_size > max_file_bytes:
        raise IngestionError(
            f"CSV size must be between 1 byte and {max_file_bytes} bytes; found {initial_stat.st_size}."
        )

    try:
        card = load_source_card(project_root, source_id)
        card.require_approved(required_actions if required_actions is not None else INGESTION_ACTIONS)
    except SourceRegistryError as exc:
        raise IngestionError(str(exc)) from exc

    temp_root = project_root / "temp"
    temp_root.mkdir(parents=True, exist_ok=True)
    created_final_paths: list[Path] = []

    with tempfile.TemporaryDirectory(prefix="part03-ingest-", dir=temp_root) as temp_name:
        work_dir = Path(temp_name)
        snapshot_path = work_dir / "input.snapshot"

        try:
            with input_path.open("rb") as source:
                opened_stat = os.fstat(source.fileno())
                file_sha, snapshot_size = _hash_stream_copy(source, snapshot_path)
                closed_stat = os.fstat(source.fileno())
            final_stat = input_path.stat()
        except OSError as exc:
            raise IngestionError(f"Could not create a stable input snapshot: {exc}") from exc

        def identity(stat: os.stat_result) -> tuple[int, int, int]:
            return (stat.st_size, stat.st_mtime_ns, getattr(stat, "st_ino", 0))

        if (
            snapshot_size != initial_stat.st_size
            or identity(opened_stat) != identity(closed_stat)
            or identity(initial_stat) != identity(final_stat)
            or sha256_file(input_path) != file_sha
        ):
            raise IngestionError(
                "Input file changed while being snapshotted; no project data artifacts were written."
            )

        if snapshot_size > max_file_bytes:
            raise IngestionError("Input snapshot exceeds the configured maximum file size")

        raw_relative = Path("data") / "raw" / source_id / f"{file_sha}.csv"
        staging_relative = Path("data") / "staging" / source_id / f"{file_sha}.jsonl"
        processed_relative = Path("data") / "processed" / source_id / f"{file_sha}.jsonl"
        quarantine_relative = Path("data") / "quarantine" / source_id / f"{file_sha}.jsonl"
        manifest_relative = Path("data") / "manifests" / source_id / f"{file_sha}.json"

        relatives = {
            "raw": raw_relative,
            "staging": staging_relative,
            "processed": processed_relative,
            "quarantine": quarantine_relative,
        }
        final_paths = {
            key: _path_inside(project_root, relative)
            for key, relative in relatives.items()
        }
        manifest_path = _path_inside(project_root, manifest_relative)

        if manifest_path.exists():
            return _verify_completed_manifest(
                manifest_path, project_root, card, file_sha, snapshot_size
            )

        collision_paths = [
            str(path) for key, path in final_paths.items()
            if key != "raw" and path.exists()
        ]
        if collision_paths:
            raise IngestionError(
                "Run output path already exists without a completed manifest; "
                "refusing to overwrite: " + "; ".join(collision_paths)
            )

        raw_exists = final_paths["raw"].exists()
        if raw_exists and sha256_file(final_paths["raw"]) != file_sha:
            raise IngestionError(
                f"Raw archive path exists with a different hash; refusing to overwrite: {final_paths['raw']}"
            )

        staged_raw = work_dir / "raw.csv"
        shutil.copyfile(snapshot_path, staged_raw)

        staged_staging = work_dir / "staging.jsonl"
        staged_processed = work_dir / "processed.jsonl"
        staged_quarantine = work_dir / "quarantine.jsonl"
        rows_seen = 0
        rows_accepted = 0
        rows_rejected = 0
        seen_keys: set[str] = set()

        try:
            with snapshot_path.open("r", encoding="utf-8-sig", newline="") as input_stream:
                reader = csv.DictReader(input_stream, strict=True)
                if reader.fieldnames is None:
                    raise IngestionError("CSV has no header row.")
                if any(not isinstance(name, str) or not name.strip() for name in reader.fieldnames):
                    raise IngestionError("CSV contains an empty column name.")
                if len(reader.fieldnames) != len(set(reader.fieldnames)):
                    raise IngestionError("CSV contains duplicate column names; ingestion is blocked.")
                missing_headers = [column for column in REQUIRED_COLUMNS if column not in reader.fieldnames]
                if missing_headers:
                    raise IngestionError(
                        "CSV is missing required column(s): " + ", ".join(missing_headers)
                    )

                with staged_staging.open("x", encoding="utf-8", newline="\n") as staging_stream, \
                     staged_processed.open("x", encoding="utf-8", newline="\n") as processed_stream, \
                     staged_quarantine.open("x", encoding="utf-8", newline="\n") as quarantine_stream:
                    for row_number, raw in enumerate(reader, start=2):
                        rows_seen += 1
                        extra_values = raw.pop(None, None)
                        if extra_values:
                            issue = {
                                "severity": "error",
                                "issue_code": "extra_csv_fields",
                                "message": "CSV row contains more values than the header defines.",
                            }
                            rejected = {
                                "row_number": row_number,
                                "raw_payload": {**raw, "__extra_values__": extra_values},
                                "issues": [issue],
                            }
                            rows_rejected += 1
                            _write_jsonl(quarantine_stream, rejected)
                            _write_jsonl(
                                staging_stream,
                                {
                                    "row_number": row_number,
                                    "disposition": "rejected",
                                    "record": None,
                                    "issues": [issue],
                                    "raw_payload": rejected["raw_payload"],
                                },
                            )
                            continue

                        normalized, issues = normalize_record(
                            raw, row_number, source_id, is_synthetic=(card.source_type == "synthetic")
                        )
                        if normalized is not None:
                            key = normalized["natural_key_sha256"]
                            if key in seen_keys:
                                normalized = None
                                issues = [{
                                    "severity": "error",
                                    "issue_code": "duplicate_natural_key",
                                    "message": "Duplicate natural key in the same source file.",
                                }]
                            else:
                                seen_keys.add(key)

                        if normalized is not None:
                            rows_accepted += 1
                            _write_jsonl(processed_stream, normalized)
                            _write_jsonl(
                                staging_stream,
                                {
                                    "row_number": row_number,
                                    "disposition": "accepted",
                                    "record": normalized,
                                    "issues": [],
                                },
                            )
                        else:
                            rows_rejected += 1
                            rejected = {
                                "row_number": row_number,
                                "raw_payload": raw,
                                "issues": issues,
                            }
                            _write_jsonl(quarantine_stream, rejected)
                            _write_jsonl(
                                staging_stream,
                                {
                                    "row_number": row_number,
                                    "disposition": "rejected",
                                    "record": None,
                                    "issues": issues,
                                    "raw_payload": raw,
                                },
                            )
        except UnicodeDecodeError as exc:
            raise IngestionError("CSV must be UTF-8 or UTF-8 with BOM.") from exc
        except csv.Error as exc:
            raise IngestionError(f"CSV parsing failed: {exc}") from exc

        if rows_seen == 0:
            raise IngestionError("CSV contains no data rows; no run outputs were written.")

        staged_artifacts = {
            "raw": staged_raw,
            "staging": staged_staging,
            "processed": staged_processed,
            "quarantine": staged_quarantine,
        }
        artifact_sha = {
            _relative_posix(relatives[key]): sha256_file(staged_artifacts[key])
            for key in staged_artifacts
        }
        if artifact_sha[_relative_posix(raw_relative)] != file_sha:
            raise IngestionError("Staged raw archive does not match the original input SHA-256")

        manifest = {
            "schema_version": 1,
            "status": "completed",
            "source_id": card.source_id,
            "source_rights_status": card.rights_status,
            "source_approved_by": card.approved_by,
            "source_approval_reference": card.approval_reference,
            "source_permitted_actions": list(card.permitted_actions),
            "source_allowed_use": card.allowed_use,
            "source_attribution": card.attribution,
            "source_license_or_terms": card.license_or_terms,
            "source_url": card.source_url,
            "source_retrieval_method": card.retrieval_method,
            "run_id": file_sha,
            "input_filename": input_path.name,
            "input_sha256": file_sha,
            "input_size_bytes": snapshot_size,
            "rows_seen": rows_seen,
            "rows_accepted": rows_accepted,
            "rows_rejected": rows_rejected,
            "artifact_paths": {
                key: _relative_posix(relative) for key, relative in relatives.items()
            },
            "artifact_sha256": artifact_sha,
            "idempotent_replay": False,
        }
        staged_manifest = work_dir / "manifest.json"
        staged_manifest.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

        try:
            if not raw_exists:
                _promote_exclusive(staged_raw, final_paths["raw"], created_final_paths)
            for key in ("staging", "processed", "quarantine"):
                _promote_exclusive(
                    staged_artifacts[key], final_paths[key], created_final_paths
                )
            _promote_exclusive(staged_manifest, manifest_path, created_final_paths)
        except Exception:
            # Roll back only files successfully created by this invocation.
            for created_path in reversed(created_final_paths):
                try:
                    created_path.unlink(missing_ok=True)
                except OSError:
                    pass
            raise

        return manifest


def ingest_csv(
    input_path: Path,
    project_root: Path,
    source_id: str,
    max_file_bytes: int = 50 * 1024 * 1024,
    required_actions: Iterable[str] | None = None,
) -> dict[str, Any]:
    """Governed CSV ingestion with durable append-only job events and retry tracking."""
    input_path = Path(input_path).resolve()
    project_root = Path(project_root).resolve()
    if not input_path.is_file():
        raise IngestionError(f"Input CSV does not exist: {input_path}")
    size_bytes = input_path.stat().st_size
    if size_bytes <= 0 or size_bytes > max_file_bytes:
        raise IngestionError(
            f"CSV size must be between 1 byte and {max_file_bytes} bytes; found {size_bytes}."
        )

    # Enforce source rights before creating job logs or any data artifact.
    try:
        card = load_source_card(project_root, source_id)
        card.require_approved(required_actions if required_actions is not None else INGESTION_ACTIONS)
    except SourceRegistryError as exc:
        raise IngestionError(str(exc)) from exc

    file_sha = sha256_file(input_path)
    job_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"finsight:{source_id}:{file_sha}"))
    journal = JobJournal(project_root, source_id, job_id)
    events = journal.read_events()

    if events:
        latest = IngestionJob.from_snapshot(events[-1]["job"])
        if latest.status == "completed":
            result = _ingest_csv_impl(input_path, project_root, source_id, max_file_bytes, required_actions)
            result["job_id"] = latest.job_id
            result["job_attempt_count"] = latest.attempt_count
            return result
        if latest.status in {"failed", "blocked"}:
            latest.transition("queued")
            journal.append(latest, "retry_queued")
        # A stale running state is resumed as another bounded attempt; completed files
        # are still protected by the manifest's SHA-256 verification.
        latest.transition("running", checkpoint={"stage": "input_snapshot", "input_sha256": file_sha})
        journal.append(latest, "attempt_started")
        job = latest
    else:
        job = IngestionJob(source_id=source_id, file_sha256=file_sha, job_id=job_id)
        journal.append(job, "created")
        job.transition("running", checkpoint={"stage": "input_snapshot", "input_sha256": file_sha})
        journal.append(job, "attempt_started")

    try:
        result = _ingest_csv_impl(input_path, project_root, source_id, max_file_bytes, required_actions)
        job.transition(
            "completed",
            checkpoint={"stage": "completed", "input_sha256": file_sha},
            rows_seen=int(result.get("rows_seen", 0)),
            rows_accepted=int(result.get("rows_accepted", 0)),
            rows_rejected=int(result.get("rows_rejected", 0)),
        )
        journal.append(job, "completed")
        result["job_id"] = job.job_id
        result["job_attempt_count"] = job.attempt_count
        return result
    except Exception as exc:
        message = str(exc)[:2000]
        job.transition(
            "failed",
            error_code=type(exc).__name__[:80],
            error_message=message,
            checkpoint={"stage": "failed", "input_sha256": file_sha},
        )
        journal.append(job, "failed")
        raise
