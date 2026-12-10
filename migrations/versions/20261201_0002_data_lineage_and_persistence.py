"""Extend the financial data engine with provenance, periods and retry checkpoints.

Revision ID: 20261201_0002
Revises: 20261201_0001
Create Date: 2026-12-01

This revision is prepared and validated offline only. It is not executed against PostgreSQL
by the Part 03 implementation runner.
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20261201_0002"
down_revision = "20261201_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Durable ingestion-job checkpoints and bounded retry/error evidence.
    op.add_column("source_runs", sa.Column("attempt_count", sa.Integer(), server_default="0", nullable=False), schema="source")
    op.add_column("source_runs", sa.Column("checkpoint", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False), schema="source")
    op.add_column("source_runs", sa.Column("error_code", sa.String(80), nullable=True), schema="source")
    op.add_column("source_runs", sa.Column("error_message", sa.Text(), nullable=True), schema="source")
    op.drop_constraint("ck_source_runs_nonnegative_counts", "source_runs", schema="source", type_="check")
    op.create_check_constraint(
        "ck_source_runs_nonnegative_counts",
        "source_runs",
        "rows_seen >= 0 AND rows_accepted >= 0 AND rows_rejected >= 0 AND attempt_count >= 0",
        schema="source",
    )

    # Source-file provenance and timestamps.
    op.add_column("source_files", sa.Column("source_url", sa.Text(), nullable=True), schema="source")
    op.add_column("source_files", sa.Column("external_file_id", sa.String(200), nullable=True), schema="source")
    op.add_column("source_files", sa.Column("media_type", sa.String(120), nullable=True), schema="source")
    op.add_column("source_files", sa.Column("published_at", sa.DateTime(timezone=True), nullable=True), schema="source")
    op.add_column("source_files", sa.Column("observed_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False), schema="source")

    # Record-level provenance, quality confidence and extraction metadata.
    op.add_column("source_records", sa.Column("external_record_id", sa.String(200), nullable=True), schema="source")
    op.add_column("source_records", sa.Column("source_url", sa.Text(), nullable=True), schema="source")
    op.add_column("source_records", sa.Column("published_at", sa.DateTime(timezone=True), nullable=True), schema="source")
    op.add_column("source_records", sa.Column("observed_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False), schema="source")
    op.add_column("source_records", sa.Column("extraction_method", sa.String(80), nullable=True), schema="source")
    op.add_column("source_records", sa.Column("confidence", sa.Numeric(5, 4), nullable=True), schema="source")
    op.add_column("source_records", sa.Column("mapping_version", sa.String(80), nullable=True), schema="source")
    op.add_column("source_records", sa.Column("source_version", sa.String(80), nullable=True), schema="source")
    op.add_column("source_records", sa.Column("original_concept", sa.String(160), nullable=True), schema="source")
    op.add_column("source_records", sa.Column("original_label", sa.String(300), nullable=True), schema="source")
    op.add_column("source_records", sa.Column("reported_timezone", sa.String(64), nullable=True), schema="source")
    op.create_check_constraint(
        "ck_source_records_confidence", "source_records",
        "confidence IS NULL OR (confidence >= 0 AND confidence <= 1)", schema="source",
    )

    # Preserve instant-vs-duration semantics and filing/extraction lineage on facts.
    op.alter_column("financial_facts", "currency", schema="financial", existing_type=sa.String(3), nullable=True)
    op.drop_constraint("ck_financial_facts_period_type", "financial_facts", schema="financial", type_="check")
    op.create_check_constraint(
        "ck_financial_facts_period_type", "financial_facts",
        "period_type IN ('annual', 'quarterly', 'monthly', 'instant', 'other')", schema="financial",
    )
    fact_columns = [
        sa.Column("period_kind", sa.String(20), server_default="duration", nullable=False),
        sa.Column("period_start", sa.Date(), nullable=True),
        sa.Column("fiscal_year", sa.Integer(), nullable=True),
        sa.Column("fiscal_period", sa.String(8), nullable=True),
        sa.Column("statement_type", sa.String(20), server_default="other", nullable=False),
        sa.Column("original_concept", sa.String(160), nullable=True),
        sa.Column("original_label", sa.String(300), nullable=True),
        sa.Column("external_record_id", sa.String(200), nullable=True),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column("filed_at", sa.Date(), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("observed_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("reported_timezone", sa.String(64), nullable=True),
        sa.Column("scale", sa.Integer(), server_default="0", nullable=False),
        sa.Column("extraction_method", sa.String(80), nullable=True),
        sa.Column("confidence", sa.Numeric(5, 4), nullable=True),
        sa.Column("mapping_version", sa.String(80), nullable=True),
        sa.Column("is_synthetic", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("is_delayed", sa.Boolean(), nullable=True),
        sa.Column("adjustment_type", sa.String(40), nullable=True),
    ]
    for column in fact_columns:
        op.add_column("financial_facts", column, schema="financial")

    fact_checks = [
        ("ck_financial_facts_period_kind", "period_kind IN ('instant', 'duration')"),
        ("ck_financial_facts_period_range", "(period_start IS NULL OR period_start <= period_end) AND (period_kind <> 'instant' OR period_start IS NULL)"),
        ("ck_financial_facts_fiscal_year", "fiscal_year IS NULL OR fiscal_year BETWEEN 1900 AND 2200"),
        ("ck_financial_facts_scale", "scale BETWEEN -18 AND 18"),
        ("ck_financial_facts_confidence", "confidence IS NULL OR (confidence >= 0 AND confidence <= 1)"),
        ("ck_financial_facts_statement_type", "statement_type IN ('income_statement', 'balance_sheet', 'cash_flow', 'other')"),
    ]
    for name, expression in fact_checks:
        op.create_check_constraint(name, "financial_facts", expression, schema="financial")

    op.create_index("ix_financial_facts_external_record", "financial_facts", ["external_record_id"], schema="financial")
    op.create_index("ix_source_records_external_record", "source_records", ["external_record_id"], schema="source")


def downgrade() -> None:
    # Fail before any DDL if the old schema's stricter constraints cannot be restored.
    # This guard is emitted as SQL in offline mode and evaluated by PostgreSQL online.
    op.execute("""
    DO $finsight_p03_downgrade_guard$
    BEGIN
        IF EXISTS (
            SELECT 1 FROM financial.financial_facts WHERE currency IS NULL
        ) THEN
            RAISE EXCEPTION 'Part 03 downgrade blocked: financial_facts contains NULL currency values';
        END IF;
        IF EXISTS (
            SELECT 1 FROM financial.financial_facts
            WHERE period_type NOT IN ('annual', 'quarterly', 'monthly')
        ) THEN
            RAISE EXCEPTION 'Part 03 downgrade blocked: financial_facts contains period_type values unsupported by revision 20261201_0001';
        END IF;
    END
    $finsight_p03_downgrade_guard$
    """)

    op.drop_index("ix_source_records_external_record", table_name="source_records", schema="source")
    op.drop_index("ix_financial_facts_external_record", table_name="financial_facts", schema="financial")
    for name in (
        "ck_financial_facts_statement_type", "ck_financial_facts_confidence",
        "ck_financial_facts_scale", "ck_financial_facts_fiscal_year",
        "ck_financial_facts_period_range", "ck_financial_facts_period_kind",
    ):
        op.drop_constraint(name, "financial_facts", schema="financial", type_="check")
    for column in (
        "adjustment_type", "is_delayed", "is_synthetic", "mapping_version", "confidence",
        "extraction_method", "scale", "reported_timezone", "observed_at", "published_at",
        "filed_at", "source_url", "external_record_id", "original_label", "original_concept",
        "statement_type", "fiscal_period", "fiscal_year", "period_start", "period_kind",
    ):
        op.drop_column("financial_facts", column, schema="financial")
    op.drop_constraint("ck_financial_facts_period_type", "financial_facts", schema="financial", type_="check")
    op.create_check_constraint(
        "ck_financial_facts_period_type", "financial_facts",
        "period_type IN ('annual', 'quarterly', 'monthly')", schema="financial",
    )
    op.alter_column("financial_facts", "currency", schema="financial", existing_type=sa.String(3), nullable=False)

    op.drop_constraint("ck_source_records_confidence", "source_records", schema="source", type_="check")
    for column in ("reported_timezone", "original_label", "original_concept", "source_version", "mapping_version", "confidence", "extraction_method", "observed_at", "published_at", "source_url", "external_record_id"):
        op.drop_column("source_records", column, schema="source")
    for column in ("observed_at", "published_at", "media_type", "external_file_id", "source_url"):
        op.drop_column("source_files", column, schema="source")
    op.drop_constraint("ck_source_runs_nonnegative_counts", "source_runs", schema="source", type_="check")
    op.create_check_constraint(
        "ck_source_runs_nonnegative_counts", "source_runs",
        "rows_seen >= 0 AND rows_accepted >= 0 AND rows_rejected >= 0", schema="source",
    )
    for column in ("error_message", "error_code", "checkpoint", "attempt_count"):
        op.drop_column("source_runs", column, schema="source")
