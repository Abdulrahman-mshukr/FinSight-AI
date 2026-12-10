from pathlib import Path

import pytest
from sqlalchemy.dialects import postgresql

from finsight.db.repository import (
    RepositoryError,
    SourceStorageNotApproved,
    _claim_source_run,
    build_financial_fact_insert,
    build_source_registration_insert,
    build_source_run_claim_insert,
    persist_completed_ingestion,
)
from finsight.ingestion.source_registry import load_source_card


class NoCallSession:
    def __init__(self):
        self.calls = 0
    def execute(self, statement):
        self.calls += 1
        raise AssertionError("Database session must not be touched for a source without storage permission")


def test_repository_blocks_synthetic_data_before_database_access(project_root: Path):
    session = NoCallSession()
    with pytest.raises(SourceStorageNotApproved, match="not approved for required action"):
        persist_completed_ingestion(session, project_root, "synthetic-demo", "a" * 64)
    assert session.calls == 0


def test_fact_repository_insert_is_conflict_safe_and_compiles_for_postgres():
    statement = build_financial_fact_insert({
        "fact_id": "00000000-0000-0000-0000-000000000001",
        "natural_key_sha256": "a" * 64,
        "company_id": "0000000001", "company_name": "Example", "period_end": "2024-12-31",
        "period_type": "annual", "metric_name": "revenue", "metric_value": 1,
        "currency": "USD", "unit": "USD", "source_id": "approved-source",
        "source_record_id": "00000000-0000-0000-0000-000000000002", "source_version": "1",
    })
    sql = str(statement.compile(dialect=postgresql.dialect()))
    assert "ON CONFLICT (natural_key_sha256) DO NOTHING" in sql
    assert "RETURNING financial.financial_facts.fact_id" in sql


def test_source_registration_builder_is_compilable_and_never_executes(project_root: Path):
    card = load_source_card(project_root, "synthetic-demo")
    statement = build_source_registration_insert(card)
    sql = str(statement.compile(dialect=postgresql.dialect()))
    assert "INSERT INTO source.data_sources" in sql
    assert "ON CONFLICT (source_id) DO NOTHING" in sql
    assert "permitted_actions" in sql

class _ScalarResult:
    def __init__(self, value):
        self.value = value

    def scalar_one_or_none(self):
        return self.value


class _MappingResult:
    def __init__(self, value):
        self.value = value

    def mappings(self):
        return self

    def one_or_none(self):
        return self.value


class _ScriptedSession:
    def __init__(self, *results):
        self.results = list(results)
        self.statements = []

    def execute(self, statement):
        self.statements.append(statement)
        if not self.results:
            raise AssertionError("Unexpected database statement in scripted repository test")
        return self.results.pop(0)


def test_source_run_claim_uses_atomic_postgresql_conflict_handling():
    statement = build_source_run_claim_insert("approved-source", "a" * 64, "job-123")
    sql = str(statement.compile(dialect=postgresql.dialect()))
    assert "ON CONFLICT (source_id, file_sha256) DO NOTHING" in sql
    assert "RETURNING source.source_runs.job_id" in sql


def test_source_run_claim_returns_none_when_this_call_claims_the_run():
    session = _ScriptedSession(_ScalarResult("job-123"))
    result = _claim_source_run(session, "approved-source", "a" * 64, "job-123")
    assert result is None
    assert len(session.statements) == 1


def test_completed_existing_source_run_is_reported_with_persisted_counts():
    existing = {
        "job_id": "job-123",
        "status": "completed",
        "rows_seen": 9,
        "rows_accepted": 7,
        "rows_rejected": 2,
    }
    session = _ScriptedSession(_ScalarResult(None), _MappingResult(existing))
    result = _claim_source_run(session, "approved-source", "a" * 64, "job-123")
    assert result == {
        "status": "already_persisted",
        "job_id": "job-123",
        "rows_seen": 9,
        "rows_accepted": 7,
        "rows_rejected": 2,
    }
    assert len(session.statements) == 2


@pytest.mark.parametrize("status", ["running", "failed"])
def test_noncompleted_existing_source_run_is_not_reported_as_persisted(status):
    existing = {
        "job_id": "job-123",
        "status": status,
        "rows_seen": 0,
        "rows_accepted": 0,
        "rows_rejected": 0,
    }
    session = _ScriptedSession(_ScalarResult(None), _MappingResult(existing))
    with pytest.raises(RepositoryError, match="automatic recovery is not implemented"):
        _claim_source_run(session, "approved-source", "a" * 64, "job-123")


def test_source_run_claim_fails_closed_when_conflict_row_is_not_visible():
    session = _ScriptedSession(_ScalarResult(None), _MappingResult(None))
    with pytest.raises(RepositoryError, match="existing row is not visible"):
        _claim_source_run(session, "approved-source", "a" * 64, "job-123")

