import json
from pathlib import Path

import pytest

from finsight.ingestion.jobs import IngestionJob, JobJournal
from finsight.ingestion.scope import DataScopeError, load_data_scope, validate_company_selection


def test_scope_policy_has_explicit_issuer_selection_and_no_full_coverage_claim(tmp_path: Path):
    config = Path(__file__).resolve().parents[2] / "config" / "financial_data" / "company_universe.json"
    root = tmp_path / "project"
    target = root / "config" / "financial_data"
    target.mkdir(parents=True)
    (target / "company_universe.json").write_text(config.read_text(encoding="utf-8"), encoding="utf-8")
    scope = load_data_scope(root)
    assert scope["coverage_claims"]["claim_full_market_coverage"] is False
    assert validate_company_selection(scope, "US", ["0000320193"]) == ["0000320193"]


def test_scope_rejects_wildcard_company_selection():
    scope = {"company_selection": {"mode": "explicit_per_ingestion", "allow_wildcards": False},
             "coverage_claims": {"claim_full_market_coverage": False},
             "markets": {"US": {"enabled_for_selection": True}}}
    assert validate_company_selection(scope, "US", ["320193"])
    with pytest.raises(Exception):
        validate_company_selection(scope, "US", ["*"])


def test_scope_rejects_market_without_enabled_source():
    scope = {"markets": {"OTHER": {"enabled_for_selection": False}}}
    with pytest.raises(DataScopeError):
        validate_company_selection(scope, "OTHER", ["X"])


def test_job_transitions_checkpoint_and_retry_attempts_are_recorded(tmp_path: Path):
    job = IngestionJob(source_id="synthetic-demo", file_sha256="a" * 64)
    journal = JobJournal(tmp_path, job.source_id, job.job_id)
    journal.append(job, "created")
    job.transition("running", checkpoint={"last_row": 10})
    journal.append(job, "checkpoint")
    job.transition("failed", error_code="TEMPORARY", error_message="retry later")
    journal.append(job, "failed")
    job.transition("queued")
    job.transition("running")
    job.transition("completed", rows_seen=2, rows_accepted=2, rows_rejected=0)
    journal.append(job, "completed")
    events = journal.read_events()
    assert [event["event"] for event in events] == ["created", "checkpoint", "failed", "completed"]
    assert events[-1]["job"]["attempt_count"] == 2


def test_job_journal_detects_event_tampering(tmp_path: Path):
    job = IngestionJob(source_id="synthetic-demo", file_sha256="c" * 64)
    journal = JobJournal(tmp_path, job.source_id, job.job_id)
    journal.append(job, "created")
    lines = journal.path.read_text(encoding="utf-8").splitlines()
    event = json.loads(lines[0])
    event["event"] = "tampered"
    journal.path.write_text(json.dumps(event) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        journal.read_events()


def test_completed_job_is_terminal():
    job = IngestionJob(source_id="x", file_sha256="b" * 64)
    job.transition("running")
    job.transition("completed", rows_seen=1, rows_accepted=1, rows_rejected=0)
    with pytest.raises(ValueError, match="Invalid ingestion job transition"):
        job.transition("queued")
