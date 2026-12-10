from __future__ import annotations

from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateTable

from finsight.db.models import metadata


def test_all_six_tables_are_in_the_intended_schemas():
    expected = {
        "source.data_sources", "source.source_runs", "source.source_files",
        "source.source_records", "source.data_quality_issues", "financial.financial_facts",
    }
    assert set(metadata.tables) == expected
    assert all(table.schema in {"source", "financial"} for table in metadata.tables.values())


def test_every_foreign_key_is_schema_qualified_and_resolvable():
    for table in metadata.tables.values():
        for foreign_key in table.foreign_keys:
            assert "." in foreign_key.target_fullname
            assert foreign_key.column.table in metadata.tables.values()
    assert metadata.tables["source.source_runs"].c.source_id.references(metadata.tables["source.data_sources"].c.source_id)
    assert metadata.tables["financial.financial_facts"].c.source_id.references(metadata.tables["source.data_sources"].c.source_id)


def test_postgresql_ddl_compiles_for_each_table():
    for table in metadata.sorted_tables:
        ddl = str(CreateTable(table).compile(dialect=postgresql.dialect()))
        assert f"CREATE TABLE {table.schema}.{table.name}" in ddl


def test_governance_audit_fields_are_persisted():
    table = metadata.tables["source.data_sources"]
    assert {"approved_by", "approval_reference", "notes", "permitted_actions"}.issubset(table.c.keys())
    names = {constraint.name for constraint in table.constraints}
    assert "ck_data_sources_permitted_actions" in names
    assert "ck_data_sources_approval_identity" in names


def test_unique_natural_key_and_no_duplicate_source_record_index():
    financial = metadata.tables["financial.financial_facts"]
    assert any(
        constraint.__class__.__name__ == "UniqueConstraint"
        and "natural_key_sha256" in {column.name for column in constraint.columns}
        for constraint in financial.constraints
    )
    index_names = {index.name for table in metadata.tables.values() for index in table.indexes}
    assert "ix_source_records_file_row" not in index_names
    assert {
        "ix_source_runs_status_started",
        "ix_financial_facts_company_period",
        "ix_financial_facts_source_metric",
    }.issubset(index_names)
