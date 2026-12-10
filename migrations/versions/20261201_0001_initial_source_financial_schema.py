"""Create governed source and financial schemas.

Revision ID: 20261201_0001
Revises:
Create Date: 2026-12-01

This initial migration is intentionally validated offline before any approved
online execution. It creates only the objects listed below.
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20261201_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS source")
    op.execute("CREATE SCHEMA IF NOT EXISTS financial")

    op.create_table(
        "data_sources",
        sa.Column("source_id", sa.String(80), nullable=False),
        sa.Column("display_name", sa.String(200), nullable=False),
        sa.Column("source_type", sa.String(60), nullable=False),
        sa.Column("rights_status", sa.String(20), nullable=False),
        sa.Column("allowed_use", sa.Text(), nullable=False),
        sa.Column("attribution", sa.Text(), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("retrieval_method", sa.String(100), nullable=False),
        sa.Column("license_or_terms", sa.Text(), nullable=False),
        sa.Column("approved_by", sa.String(200), nullable=False),
        sa.Column("approval_reference", sa.String(200), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column("permitted_actions", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("rights_status IN ('approved', 'pending', 'rejected')", name="ck_data_sources_rights_status"),
        sa.CheckConstraint(
            "rights_status <> 'approved' OR (length(trim(approved_by)) > 0 AND length(trim(approval_reference)) > 0)",
            name="ck_data_sources_approval_identity",
        ),
        sa.CheckConstraint(
            "(rights_status = 'approved' AND jsonb_array_length(permitted_actions) > 0) "
            "OR (rights_status IN ('pending', 'rejected') AND permitted_actions = '[]'::jsonb)",
            name="ck_data_sources_permitted_actions",
        ),
        sa.PrimaryKeyConstraint("source_id"),
        schema="source",
    )
    op.create_table(
        "source_runs",
        sa.Column("job_id", sa.String(36), nullable=False),
        sa.Column("source_id", sa.String(80), nullable=False),
        sa.Column("file_sha256", sa.String(64), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rows_seen", sa.Integer(), server_default="0", nullable=False),
        sa.Column("rows_accepted", sa.Integer(), server_default="0", nullable=False),
        sa.Column("rows_rejected", sa.Integer(), server_default="0", nullable=False),
        sa.CheckConstraint("status IN ('running', 'completed', 'failed')", name="ck_source_runs_status"),
        sa.CheckConstraint("rows_seen >= 0 AND rows_accepted >= 0 AND rows_rejected >= 0", name="ck_source_runs_nonnegative_counts"),
        sa.CheckConstraint("rows_accepted + rows_rejected = rows_seen", name="ck_source_runs_consistent_counts"),
        sa.ForeignKeyConstraint(["source_id"], ["source.data_sources.source_id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("job_id"),
        sa.UniqueConstraint("source_id", "file_sha256", name="uq_source_runs_source_file"),
        schema="source",
    )
    op.create_table(
        "source_files",
        sa.Column("file_id", sa.String(36), nullable=False),
        sa.Column("job_id", sa.String(36), nullable=False),
        sa.Column("original_filename", sa.String(500), nullable=False),
        sa.Column("archived_relative_path", sa.Text(), nullable=False),
        sa.Column("file_sha256", sa.String(64), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("size_bytes > 0", name="ck_source_files_positive_size"),
        sa.ForeignKeyConstraint(["job_id"], ["source.source_runs.job_id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("file_id"),
        schema="source",
    )
    op.create_table(
        "source_records",
        sa.Column("record_id", sa.String(36), nullable=False),
        sa.Column("file_id", sa.String(36), nullable=False),
        sa.Column("row_number", sa.Integer(), nullable=False),
        sa.Column("raw_payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("disposition", sa.String(20), nullable=False),
        sa.CheckConstraint("disposition IN ('accepted', 'rejected')", name="ck_source_records_disposition"),
        sa.CheckConstraint("row_number >= 2", name="ck_source_records_row_number"),
        sa.ForeignKeyConstraint(["file_id"], ["source.source_files.file_id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("record_id"),
        sa.UniqueConstraint("file_id", "row_number", name="uq_source_records_file_row"),
        schema="source",
    )
    op.create_table(
        "data_quality_issues",
        sa.Column("issue_id", sa.String(36), nullable=False),
        sa.Column("record_id", sa.String(36), nullable=False),
        sa.Column("severity", sa.String(12), nullable=False),
        sa.Column("issue_code", sa.String(80), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("severity IN ('info', 'warning', 'error')", name="ck_data_quality_issues_severity"),
        sa.ForeignKeyConstraint(["record_id"], ["source.source_records.record_id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("issue_id"),
        schema="source",
    )
    op.create_table(
        "financial_facts",
        sa.Column("fact_id", sa.String(36), nullable=False),
        sa.Column("natural_key_sha256", sa.String(64), nullable=False),
        sa.Column("company_id", sa.String(100), nullable=False),
        sa.Column("company_name", sa.String(300), nullable=False),
        sa.Column("period_end", sa.Date(), nullable=False),
        sa.Column("period_type", sa.String(20), nullable=False),
        sa.Column("metric_name", sa.String(160), nullable=False),
        sa.Column("metric_value", sa.Numeric(28, 8), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("unit", sa.String(60), nullable=False),
        sa.Column("source_id", sa.String(80), nullable=False),
        sa.Column("source_record_id", sa.String(36), nullable=False),
        sa.Column("source_version", sa.String(80), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("period_type IN ('annual', 'quarterly', 'monthly')", name="ck_financial_facts_period_type"),
        sa.CheckConstraint("currency ~ '^[A-Z]{3}$'", name="ck_financial_facts_currency"),
        sa.CheckConstraint("metric_value > '-Infinity'::numeric AND metric_value < 'Infinity'::numeric", name="ck_financial_facts_finite_value"),
        sa.ForeignKeyConstraint(["source_id"], ["source.data_sources.source_id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["source_record_id"], ["source.source_records.record_id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("fact_id"),
        sa.UniqueConstraint("natural_key_sha256"),
        sa.CheckConstraint("length(natural_key_sha256) = 64", name="ck_financial_facts_natural_key_sha256_length"),
        schema="financial",
    )
    op.create_index("ix_source_runs_status_started", "source_runs", ["status", "started_at"], schema="source")
    # uq_source_records_file_row creates the needed unique index; no duplicate index is added.
    op.create_index("ix_financial_facts_company_period", "financial_facts", ["company_id", "period_end"], schema="financial")
    op.create_index("ix_financial_facts_source_metric", "financial_facts", ["source_id", "metric_name"], schema="financial")


def downgrade() -> None:
    op.drop_index("ix_financial_facts_source_metric", table_name="financial_facts", schema="financial")
    op.drop_index("ix_financial_facts_company_period", table_name="financial_facts", schema="financial")
    op.drop_index("ix_source_runs_status_started", table_name="source_runs", schema="source")
    op.drop_table("financial_facts", schema="financial")
    op.drop_table("data_quality_issues", schema="source")
    op.drop_table("source_records", schema="source")
    op.drop_table("source_files", schema="source")
    op.drop_table("source_runs", schema="source")
    op.drop_table("data_sources", schema="source")
    # Deliberately do not DROP SCHEMA: schemas may contain unrelated objects.
