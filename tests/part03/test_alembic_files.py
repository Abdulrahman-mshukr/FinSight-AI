from pathlib import Path


def test_ordered_initial_and_provenance_revisions_exist():
    root = Path(__file__).resolve().parents[2]
    revisions = sorted((root / "migrations" / "versions").glob("*.py"))
    assert len(revisions) == 2
    initial = revisions[0].read_text(encoding="utf-8")
    extension = revisions[1].read_text(encoding="utf-8")
    assert 'revision = "20261201_0001"' in initial
    assert 'CREATE SCHEMA IF NOT EXISTS source' in initial
    assert 'CREATE SCHEMA IF NOT EXISTS financial' in initial
    assert '"source.data_sources.source_id"' in initial
    assert '"source.source_records.record_id"' in initial
    assert 'op.execute("DROP SCHEMA' not in initial
    assert 'revision = "20261201_0002"' in extension
    assert 'down_revision = "20261201_0001"' in extension
    assert 'external_record_id' in extension
    assert 'checkpoint' in extension
    assert 'DROP SCHEMA' not in extension


def test_migration_persists_source_governance_and_has_no_duplicate_index():
    root = Path(__file__).resolve().parents[2]
    text = next((root / "migrations" / "versions").glob("*.py")).read_text(encoding="utf-8")
    for token in ("approved_by", "approval_reference", "permitted_actions", "notes", "ck_data_sources_permitted_actions", "ck_financial_facts_natural_key_sha256_length"):
        assert f'"{token}"' in text
    assert 'op.create_index("ix_source_records_file_row"' not in text
    assert 'sa.UniqueConstraint("file_id", "row_number"' in text


def test_migration_downgrade_does_not_drop_schemas():
    root = Path(__file__).resolve().parents[2]
    text = next((root / "migrations" / "versions").glob("*.py")).read_text(encoding="utf-8")
    downgrade = text.split("def downgrade() -> None:", 1)[1]
    assert 'op.execute("DROP SCHEMA' not in downgrade
    assert 'op.drop_schema(' not in downgrade



def test_provenance_downgrade_checks_legacy_currency_and_period_constraints_first():
    root = Path(__file__).resolve().parents[2]
    extension_path = root / "migrations" / "versions" / "20261201_0002_data_lineage_and_persistence.py"
    text = extension_path.read_text(encoding="utf-8")
    downgrade = text.split("def downgrade() -> None:", 1)[1]
    guard = downgrade.index("DO $finsight_p03_downgrade_guard$")
    first_destructive_operation = downgrade.index("op.drop_index(")
    assert guard < first_destructive_operation
    assert "WHERE currency IS NULL" in downgrade
    assert "period_type NOT IN ('annual', 'quarterly', 'monthly')" in downgrade
    assert "RAISE EXCEPTION" in downgrade
