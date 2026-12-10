from __future__ import annotations

import json
from pathlib import Path

import pytest

from finsight.ingestion import pipeline
from finsight.ingestion.pipeline import IngestionError, ingest_csv


def test_synthetic_ingestion_streams_and_separates_accepted_and_quarantined_rows(project_root: Path, sample_csv: Path):
    result = ingest_csv(sample_csv, project_root, "synthetic-demo")
    assert result["status"] == "completed"
    assert result["rows_seen"] == 4
    assert result["rows_accepted"] == 3
    assert result["rows_rejected"] == 1
    processed = project_root / result["artifact_paths"]["processed"]
    quarantined = project_root / result["artifact_paths"]["quarantine"]
    assert len(processed.read_text(encoding="utf-8").splitlines()) == 3
    assert len(quarantined.read_text(encoding="utf-8").splitlines()) == 1
    assert (project_root / result["artifact_paths"]["raw"]).is_file()
    assert result["source_approved_by"] == "project-owner"
    assert result["job_attempt_count"] == 1
    job_files = list((project_root / "data" / "jobs" / "synthetic-demo").glob("*.jsonl"))
    assert len(job_files) == 1
    job_events = [json.loads(line) for line in job_files[0].read_text(encoding="utf-8").splitlines()]
    assert [event["event"] for event in job_events] == ["created", "attempt_started", "completed"]


def test_same_input_is_idempotent_and_all_artifacts_are_verified(project_root: Path, sample_csv: Path):
    first = ingest_csv(sample_csv, project_root, "synthetic-demo")
    manifest_path = project_root / "data" / "manifests" / "synthetic-demo" / f"{first['input_sha256']}.json"
    original_manifest_bytes = manifest_path.read_bytes()
    second = ingest_csv(sample_csv, project_root, "synthetic-demo")
    assert second["idempotent_replay"] is True
    assert manifest_path.read_bytes() == original_manifest_bytes
    assert second["job_id"] == first["job_id"]


def test_tampered_existing_artifact_blocks_idempotent_replay(project_root: Path, sample_csv: Path):
    result = ingest_csv(sample_csv, project_root, "synthetic-demo")
    processed = project_root / result["artifact_paths"]["processed"]
    processed.write_text("tampered\n", encoding="utf-8")
    with pytest.raises(IngestionError, match="missing or has changed"):
        ingest_csv(sample_csv, project_root, "synthetic-demo")


def test_pending_source_is_blocked_without_project_data_writes(project_root: Path, sample_csv: Path):
    with pytest.raises(IngestionError, match="not approved"):
        ingest_csv(sample_csv, project_root, "sec-edgar-candidate")
    assert not (project_root / "data").exists()


def test_duplicate_natural_key_is_quarantined(project_root: Path, tmp_path: Path):
    csv_path = tmp_path / "duplicate.csv"
    row = "SYN001,Synthetic One,2024-12-31,annual,revenue,10,SAR,million,synthetic-demo,1"
    csv_path.write_text(
        "company_id,company_name,period_end,period_type,metric_name,metric_value,currency,unit,source_id,source_version\n"
        + row + "\n" + row + "\n", encoding="utf-8")
    result = ingest_csv(csv_path, project_root, "synthetic-demo")
    assert result["rows_accepted"] == 1
    assert result["rows_rejected"] == 1
    quarantine = project_root / result["artifact_paths"]["quarantine"]
    issue = json.loads(quarantine.read_text(encoding="utf-8").splitlines()[0])
    assert issue["issues"][0]["issue_code"] == "duplicate_natural_key"


def test_duplicate_headers_are_rejected_before_outputs(project_root: Path, tmp_path: Path):
    bad = tmp_path / "duplicate-headers.csv"
    bad.write_text(
        "company_id,company_id,company_name,period_end,period_type,metric_name,metric_value,currency,unit,source_id,source_version\n",
        encoding="utf-8",
    )
    with pytest.raises(IngestionError, match="duplicate column names"):
        ingest_csv(bad, project_root, "synthetic-demo")
    data_root = project_root / "data"
    assert (data_root / "jobs" / "synthetic-demo").is_dir()
    assert not any(path.is_file() for path in data_root.rglob("*") if "jobs" not in path.parts)


def test_extra_csv_fields_are_quarantined(project_root: Path, tmp_path: Path):
    extra = tmp_path / "extra-field.csv"
    extra.write_text(
        "company_id,company_name,period_end,period_type,metric_name,metric_value,currency,unit,source_id,source_version\n"
        "SYN001,Synthetic One,2024-12-31,annual,revenue,1,SAR,million,synthetic-demo,1,unexpected\n",
        encoding="utf-8",
    )
    result = ingest_csv(extra, project_root, "synthetic-demo")
    assert result["rows_seen"] == 1
    assert result["rows_accepted"] == 0
    assert result["rows_rejected"] == 1
    quarantine = project_root / result["artifact_paths"]["quarantine"]
    assert json.loads(quarantine.read_text(encoding="utf-8").splitlines()[0])["issues"][0]["issue_code"] == "extra_csv_fields"


def test_malformed_manifest_paths_block_replay(project_root: Path, sample_csv: Path):
    result = ingest_csv(sample_csv, project_root, "synthetic-demo")
    manifest_path = project_root / "data" / "manifests" / "synthetic-demo" / f"{result['input_sha256']}.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["artifact_paths"]["processed"] = "../../outside.jsonl"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(IngestionError, match="expected paths"):
        ingest_csv(sample_csv, project_root, "synthetic-demo")


def test_collision_without_manifest_is_never_overwritten(project_root: Path, sample_csv: Path):
    # Establish the content hash without writing through the pipeline.
    import hashlib
    digest = hashlib.sha256(sample_csv.read_bytes()).hexdigest()
    collision = project_root / "data" / "processed" / "synthetic-demo" / f"{digest}.jsonl"
    collision.parent.mkdir(parents=True)
    collision.write_text("preserve-me\n", encoding="utf-8")
    with pytest.raises(IngestionError, match="without a completed manifest"):
        ingest_csv(sample_csv, project_root, "synthetic-demo")
    assert collision.read_text(encoding="utf-8") == "preserve-me\n"


def test_promotion_failure_rolls_back_only_new_files(project_root: Path, sample_csv: Path, monkeypatch):
    calls = {"count": 0}
    original = pipeline._promote_exclusive

    def fail_on_third(staged, destination, created):
        calls["count"] += 1
        if calls["count"] == 3:
            raise OSError("simulated promotion fault")
        return original(staged, destination, created)

    monkeypatch.setattr(pipeline, "_promote_exclusive", fail_on_third)
    with pytest.raises(OSError, match="simulated promotion fault"):
        ingest_csv(sample_csv, project_root, "synthetic-demo")
    data_root = project_root / "data"
    assert (data_root / "jobs" / "synthetic-demo").is_dir()
    assert not any(path.is_file() for path in data_root.rglob("*") if "jobs" not in path.parts)


def test_changed_source_approval_metadata_invalidates_replay(project_root: Path, sample_csv: Path):
    result = ingest_csv(sample_csv, project_root, "synthetic-demo")
    registry_path = project_root / "config" / "financial_data" / "source_registry.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    registry["sources"][0]["approval_reference"] = "REVISED-REFERENCE"
    registry_path.write_text(json.dumps(registry), encoding="utf-8")
    with pytest.raises(IngestionError, match="does not match this input"):
        ingest_csv(sample_csv, project_root, "synthetic-demo")


def test_input_changed_during_snapshot_is_blocked(project_root: Path, sample_csv: Path, monkeypatch):
    original = pipeline._hash_stream_copy

    def snapshot_then_mutate(stream, destination):
        result = original(stream, destination)
        sample_csv.write_text(sample_csv.read_text(encoding="utf-8") + "\n", encoding="utf-8")
        return result

    monkeypatch.setattr(pipeline, "_hash_stream_copy", snapshot_then_mutate)
    with pytest.raises(IngestionError, match="changed while being snapshotted"):
        ingest_csv(sample_csv, project_root, "synthetic-demo")
    data_root = project_root / "data"
    assert (data_root / "jobs" / "synthetic-demo").is_dir()
    assert not any(path.is_file() for path in data_root.rglob("*") if "jobs" not in path.parts)


def test_file_size_limit_is_enforced_before_archive(project_root: Path, sample_csv: Path):
    with pytest.raises(IngestionError, match="CSV size must be between"):
        ingest_csv(sample_csv, project_root, "synthetic-demo", max_file_bytes=10)
    assert not (project_root / "data").exists()


def test_malformed_csv_quoting_is_rejected_without_final_artifacts(project_root: Path, tmp_path: Path):
    malformed = tmp_path / "malformed.csv"
    malformed.write_text(
        "company_id,company_name,period_end,period_type,metric_name,metric_value,currency,unit,source_id,source_version\n"
        '"SYN001,Synthetic One,2024-12-31,annual,revenue,1,SAR,million,synthetic-demo,1\n',
        encoding="utf-8",
    )
    with pytest.raises(IngestionError, match="CSV parsing failed"):
        ingest_csv(malformed, project_root, "synthetic-demo")
    data_root = project_root / "data"
    assert (data_root / "jobs" / "synthetic-demo").is_dir()
    assert not any(path.is_file() for path in data_root.rglob("*") if "jobs" not in path.parts)


def test_failed_ingestion_is_journalled_and_retry_attempt_is_counted(project_root: Path, sample_csv: Path, monkeypatch):
    original = pipeline._promote_exclusive
    calls = {"count": 0}
    def fail_once(staged, destination, created):
        calls["count"] += 1
        if calls["count"] == 1:
            raise OSError("temporary archive fault")
        return original(staged, destination, created)
    monkeypatch.setattr(pipeline, "_promote_exclusive", fail_once)
    with pytest.raises(OSError, match="temporary archive fault"):
        ingest_csv(sample_csv, project_root, "synthetic-demo")
    monkeypatch.setattr(pipeline, "_promote_exclusive", original)
    result = ingest_csv(sample_csv, project_root, "synthetic-demo")
    assert result["job_attempt_count"] == 2
    log = next((project_root / "data" / "jobs" / "synthetic-demo").glob("*.jsonl"))
    events = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    assert [event["event"] for event in events] == [
        "created", "attempt_started", "failed", "retry_queued", "attempt_started", "completed"
    ]
