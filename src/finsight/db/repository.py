from __future__ import annotations

import json
import uuid
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import insert as pg_insert

from finsight.ingestion.source_registry import SourceRegistryError, load_source_card
from .models import data_sources, financial_facts, quality_issues, source_files, source_records, source_runs


class RepositoryError(RuntimeError):
    pass


class SourceStorageNotApproved(RepositoryError):
    pass


def _parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise RepositoryError("Provenance timestamps must include a timezone")
    return parsed


def build_source_registration_insert(card: Any):
    """Build (but never execute) a source-registry insert from an approved SourceCard."""
    card.require_approved()
    return pg_insert(data_sources).values(
        source_id=card.source_id,
        display_name=card.display_name,
        source_type=card.source_type,
        rights_status=card.rights_status,
        allowed_use=card.allowed_use,
        attribution=card.attribution,
        source_url=card.source_url,
        retrieval_method=card.retrieval_method,
        license_or_terms=card.license_or_terms,
        approved_by=card.approved_by,
        approval_reference=card.approval_reference,
        notes=card.notes,
        permitted_actions=list(card.permitted_actions),
    ).on_conflict_do_nothing(index_elements=[data_sources.c.source_id]).returning(data_sources.c.source_id)


def build_financial_fact_insert(values: dict[str, Any]):
    """Create a PostgreSQL conflict-safe fact insert; does not execute it."""
    return pg_insert(financial_facts).values(**values).on_conflict_do_nothing(
        index_elements=[financial_facts.c.natural_key_sha256]
    ).returning(financial_facts.c.fact_id)


def build_source_run_claim_insert(source_id: str, input_sha256: str, job_id: str):
    """Build an atomic idempotent claim for one source/file ingestion run."""
    return pg_insert(source_runs).values(
        job_id=job_id,
        source_id=source_id,
        file_sha256=input_sha256,
        status="running",
        attempt_count=1,
        checkpoint={"stage": "database_persist", "input_sha256": input_sha256},
        rows_seen=0,
        rows_accepted=0,
        rows_rejected=0,
    ).on_conflict_do_nothing(
        index_elements=[source_runs.c.source_id, source_runs.c.file_sha256]
    ).returning(source_runs.c.job_id)


def _claim_source_run(
    session: Any, source_id: str, input_sha256: str, job_id: str
) -> dict[str, Any] | None:
    """Atomically claim a run, or report a previously completed run.

    Returns None when this transaction inserted the run. An existing running or
    failed run is never misreported as persisted; it requires an explicit recovery
    procedure, which is intentionally outside this repository operation.
    """
    inserted_job_id = session.execute(
        build_source_run_claim_insert(source_id, input_sha256, job_id)
    ).scalar_one_or_none()
    if inserted_job_id is not None:
        if str(inserted_job_id) != job_id:
            raise RepositoryError("The claimed source run returned an unexpected job identifier")
        return None

    existing = session.execute(
        sa.select(
            source_runs.c.job_id,
            source_runs.c.status,
            source_runs.c.rows_seen,
            source_runs.c.rows_accepted,
            source_runs.c.rows_rejected,
        ).where(
            source_runs.c.source_id == source_id,
            source_runs.c.file_sha256 == input_sha256,
        ).with_for_update()
    ).mappings().one_or_none()
    if existing is None:
        raise RepositoryError(
            "A concurrent source-run conflict was detected, but the existing row is not visible; "
            "retry the complete caller transaction."
        )

    existing_status = existing["status"]
    if existing_status != "completed":
        raise RepositoryError(
            f"An ingestion run for this source/file already exists with status {existing_status!r}; "
            "automatic recovery is not implemented. Inspect the existing run before retrying."
        )

    return {
        "status": "already_persisted",
        "job_id": existing["job_id"],
        "rows_seen": int(existing["rows_seen"]),
        "rows_accepted": int(existing["rows_accepted"]),
        "rows_rejected": int(existing["rows_rejected"]),
    }


def persist_completed_ingestion(
    session: Any, project_root: Path, source_id: str, input_sha256: str
) -> dict[str, Any]:
    """Persist a verified local ingestion within the caller's transaction.

    This function deliberately never commits. The caller owns transaction boundaries.
    It refuses all sources without an explicit local_database_storage approval.
    """
    root = Path(project_root).resolve()
    try:
        card = load_source_card(root, source_id)
        card.require_approved({"local_database_storage"})
    except SourceRegistryError as exc:
        raise SourceStorageNotApproved(str(exc)) from exc

    manifest_path = root / "data" / "manifests" / source_id / f"{input_sha256}.json"
    if not manifest_path.is_file():
        raise RepositoryError(f"Completed ingestion manifest not found: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if (
        not isinstance(manifest, dict)
        or manifest.get("status") != "completed"
        or manifest.get("input_sha256") != input_sha256
        or manifest.get("source_id") != source_id
        or manifest.get("schema_version") != 1
    ):
        raise RepositoryError("Only a completed manifest matching the source and supplied SHA-256 can be persisted")
    expected_paths = {
        "raw": f"data/raw/{source_id}/{input_sha256}.csv",
        "staging": f"data/staging/{source_id}/{input_sha256}.jsonl",
        "processed": f"data/processed/{source_id}/{input_sha256}.jsonl",
        "quarantine": f"data/quarantine/{source_id}/{input_sha256}.jsonl",
    }
    artifact_paths = manifest.get("artifact_paths")
    artifact_hashes = manifest.get("artifact_sha256")
    if artifact_paths != expected_paths or not isinstance(artifact_hashes, dict):
        raise RepositoryError("Manifest artifact paths do not match the content-addressed ingestion contract")
    if set(artifact_hashes) != set(expected_paths.values()):
        raise RepositoryError("Manifest is missing required artifact hashes")
    expected_manifest_fields = {
        "source_rights_status": card.rights_status,
        "source_approved_by": card.approved_by,
        "source_approval_reference": card.approval_reference,
        "source_permitted_actions": list(card.permitted_actions),
        "source_allowed_use": card.allowed_use,
        "source_attribution": card.attribution,
        "source_license_or_terms": card.license_or_terms,
        "source_url": card.source_url,
        "source_retrieval_method": card.retrieval_method,
    }
    for field, expected in expected_manifest_fields.items():
        if manifest.get(field) != expected:
            raise RepositoryError(f"Manifest source-governance field mismatch: {field}")
    for kind, relative in artifact_paths.items():
        target = (root / relative).resolve()
        try:
            target.relative_to(root)
        except ValueError as exc:
            raise RepositoryError("Manifest artifact path escapes the project root") from exc
        if not target.is_file():
            raise RepositoryError(f"Manifest artifact is missing: {target}")
        import hashlib
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        if digest != artifact_hashes.get(relative):
            raise RepositoryError(f"Manifest artifact hash mismatch: {target}")

    # Verify database-side governance before any write. This is a DB read only.
    db_source = session.execute(
        sa.select(data_sources).where(data_sources.c.source_id == source_id)
    ).mappings().one_or_none()
    if db_source is None:
        raise SourceStorageNotApproved("Source is not registered in the database; no auto-approval or auto-seeding is performed")
    db_actions = set(db_source.get("permitted_actions") or [])
    if db_source.get("rights_status") != "approved" or "local_database_storage" not in db_actions:
        raise SourceStorageNotApproved("Database source record does not permit local_database_storage")
    expected_governance = {
        "display_name": card.display_name,
        "source_type": card.source_type,
        "allowed_use": card.allowed_use,
        "attribution": card.attribution,
        "source_url": card.source_url,
        "retrieval_method": card.retrieval_method,
        "license_or_terms": card.license_or_terms,
        "approved_by": card.approved_by,
        "approval_reference": card.approval_reference,
        "notes": card.notes,
    }
    mismatches = [
        field for field, expected in expected_governance.items()
        if db_source.get(field) != expected
    ]
    if set(db_actions) != set(card.permitted_actions):
        mismatches.append("permitted_actions")
    if mismatches:
        raise SourceStorageNotApproved(
            "Database and file source-governance records differ: " + ", ".join(sorted(mismatches))
        )

    staging_relative = artifact_paths.get("staging")
    raw_relative = artifact_paths.get("raw")
    if not staging_relative or not raw_relative:
        raise RepositoryError("Manifest must include raw and staging artifacts")
    staging_path = root / staging_relative
    raw_path = root / raw_relative

    job_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"finsight:{source_id}:{input_sha256}"))
    file_id = str(uuid.uuid4())
    rows_seen = rows_accepted = rows_rejected = 0

    # Savepoint ensures a caller can catch a failure without partially persisting this import.
    # The unique (source_id, file_sha256) claim is atomic under concurrent requests.
    with session.begin_nested():
        existing_result = _claim_source_run(session, source_id, input_sha256, job_id)
        if existing_result is not None:
            return existing_result

        session.execute(sa.insert(source_files).values(
            file_id=file_id, job_id=job_id, original_filename=manifest.get("input_filename", raw_path.name),
            archived_relative_path=raw_relative, file_sha256=input_sha256,
            size_bytes=int(manifest.get("input_size_bytes", raw_path.stat().st_size)),
            source_url=card.source_url, external_file_id=None, media_type="text/csv",
            observed_at=datetime.now().astimezone(),
        ))

        with staging_path.open("r", encoding="utf-8") as stream:
            for line in stream:
                if not line.strip():
                    continue
                staged = json.loads(line)
                rows_seen += 1
                record = staged.get("record") or {}
                row_number = int(staged["row_number"])
                raw_payload = staged.get("raw_payload") or record.get("raw_payload") or {}
                issues = staged.get("issues") or []
                record_id = str(uuid.uuid4())
                disposition = staged.get("disposition", "rejected")
                observed_at = _parse_datetime(record.get("observed_at")) or datetime.now().astimezone()
                session.execute(sa.insert(source_records).values(
                    record_id=record_id, file_id=file_id, row_number=row_number,
                    raw_payload=raw_payload, disposition=disposition,
                    external_record_id=record.get("external_record_id"), source_url=record.get("source_url") or card.source_url,
                    published_at=_parse_datetime(record.get("published_at")), observed_at=observed_at,
                    extraction_method=record.get("extraction_method", "csv-import"),
                    confidence=Decimal(record["confidence"]) if record.get("confidence") is not None else None,
                    mapping_version=record.get("mapping_version", "1"),
                    source_version=record.get("source_version", "1"),
                    original_concept=record.get("original_concept"),
                    original_label=record.get("original_label"),
                    reported_timezone=record.get("reported_timezone"),
                ))

                if disposition == "accepted":
                    fact_values = {
                        "fact_id": str(uuid.uuid4()),
                        "natural_key_sha256": record["natural_key_sha256"],
                        "company_id": record["company_id"], "company_name": record["company_name"],
                        "period_end": record["period_end"], "period_type": record["period_type"],
                        "metric_name": record["metric_name"], "metric_value": Decimal(record["metric_value"]),
                        "currency": record.get("currency") or None, "unit": record["unit"],
                        "source_id": source_id, "source_record_id": record_id,
                        "source_version": record.get("source_version", "1"),
                        "period_kind": record.get("period_kind", "duration"),
                        "period_start": record.get("period_start"), "fiscal_year": record.get("fiscal_year"),
                        "fiscal_period": record.get("fiscal_period"),
                        "statement_type": record.get("statement_type", "other"),
                        "original_concept": record.get("original_concept"),
                        "original_label": record.get("original_label", record["metric_name"]),
                        "external_record_id": record.get("external_record_id"),
                        "source_url": record.get("source_url") or card.source_url,
                        "filed_at": record.get("filed_at"),
                        "published_at": _parse_datetime(record.get("published_at")),
                        "observed_at": observed_at,
                        "reported_timezone": record.get("reported_timezone"), "scale": int(record.get("scale", 0)),
                        "extraction_method": record.get("extraction_method", "csv-import"),
                        "confidence": Decimal(record["confidence"]) if record.get("confidence") is not None else None,
                        "mapping_version": record.get("mapping_version", "1"),
                        "is_synthetic": bool(record.get("is_synthetic", False)),
                        "is_delayed": record.get("is_delayed"), "adjustment_type": record.get("adjustment_type"),
                    }
                    inserted = session.execute(build_financial_fact_insert(fact_values)).scalar_one_or_none()
                    if inserted is None:
                        disposition = "rejected"
                        rows_rejected += 1
                        session.execute(sa.update(source_records).where(
                            source_records.c.record_id == record_id
                        ).values(disposition="rejected"))
                        issues = list(issues) + [{
                            "severity": "warning", "issue_code": "duplicate_natural_key_across_files",
                            "message": "A fact with this natural key already exists; the new record was retained in lineage and not inserted into canonical facts.",
                        }]
                    else:
                        rows_accepted += 1
                else:
                    rows_rejected += 1

                for issue in issues:
                    session.execute(sa.insert(quality_issues).values(
                        issue_id=str(uuid.uuid4()), record_id=record_id,
                        severity=issue.get("severity", "error"),
                        issue_code=issue.get("issue_code", "unspecified_quality_issue"),
                        message=issue.get("message", "No message supplied"),
                    ))

        if (rows_seen, rows_accepted + rows_rejected) != (
            int(manifest.get("rows_seen", -1)),
            int(manifest.get("rows_accepted", -2)) + int(manifest.get("rows_rejected", -2)),
        ):
            raise RepositoryError("Staging row counts do not reconcile with the completed local manifest")
        if rows_seen != int(manifest.get("rows_seen", -1)):
            raise RepositoryError("Staging row count differs from the completed local manifest")

        session.execute(sa.update(source_runs).where(source_runs.c.job_id == job_id).values(
            status="completed", finished_at=datetime.now().astimezone(),
            rows_seen=rows_seen, rows_accepted=rows_accepted, rows_rejected=rows_rejected,
            checkpoint={"stage": "completed", "file_id": file_id},
            error_code=None, error_message=None,
        ))

    return {"status": "persisted", "job_id": job_id, "file_id": file_id,
            "rows_seen": rows_seen, "rows_accepted": rows_accepted, "rows_rejected": rows_rejected}
