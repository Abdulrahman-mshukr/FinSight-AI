from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.schema import MetaData

metadata = MetaData()

# Source-governance and lineage tables live in the explicit `source` schema.
data_sources = sa.Table(
    "data_sources", metadata,
    sa.Column("source_id", sa.String(80), primary_key=True),
    sa.Column("display_name", sa.String(200), nullable=False),
    sa.Column("source_type", sa.String(60), nullable=False),
    sa.Column("rights_status", sa.String(20), nullable=False),
    sa.Column("allowed_use", sa.Text, nullable=False),
    sa.Column("attribution", sa.Text, nullable=False),
    sa.Column("source_url", sa.Text, nullable=False),
    sa.Column("retrieval_method", sa.String(100), nullable=False),
    sa.Column("license_or_terms", sa.Text, nullable=False),
    sa.Column("approved_by", sa.String(200), nullable=False),
    sa.Column("approval_reference", sa.String(200), nullable=False),
    sa.Column("notes", sa.Text, nullable=False),
    sa.Column("permitted_actions", JSONB, nullable=False, server_default=sa.text("'[]'::jsonb")),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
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
    schema="source",
)

source_runs = sa.Table(
    "source_runs", metadata,
    sa.Column("job_id", sa.String(36), primary_key=True),
    sa.Column("source_id", sa.String(80), sa.ForeignKey("source.data_sources.source_id", ondelete="RESTRICT"), nullable=False),
    sa.Column("file_sha256", sa.String(64), nullable=False),
    sa.Column("status", sa.String(20), nullable=False),
    sa.Column("started_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    sa.Column("finished_at", sa.DateTime(timezone=True)),
    sa.Column("rows_seen", sa.Integer, nullable=False, server_default="0"),
    sa.Column("rows_accepted", sa.Integer, nullable=False, server_default="0"),
    sa.Column("rows_rejected", sa.Integer, nullable=False, server_default="0"),
    sa.Column("attempt_count", sa.Integer, nullable=False, server_default="0"),
    sa.Column("checkpoint", JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
    sa.Column("error_code", sa.String(80)),
    sa.Column("error_message", sa.Text),
    sa.UniqueConstraint("source_id", "file_sha256", name="uq_source_runs_source_file"),
    sa.CheckConstraint("status IN ('running', 'completed', 'failed')", name="ck_source_runs_status"),
    sa.CheckConstraint("rows_seen >= 0 AND rows_accepted >= 0 AND rows_rejected >= 0 AND attempt_count >= 0", name="ck_source_runs_nonnegative_counts"),
    sa.CheckConstraint("rows_accepted + rows_rejected = rows_seen", name="ck_source_runs_consistent_counts"),
    schema="source",
)

source_files = sa.Table(
    "source_files", metadata,
    sa.Column("file_id", sa.String(36), primary_key=True),
    sa.Column("job_id", sa.String(36), sa.ForeignKey("source.source_runs.job_id", ondelete="RESTRICT"), nullable=False),
    sa.Column("original_filename", sa.String(500), nullable=False),
    sa.Column("archived_relative_path", sa.Text, nullable=False),
    sa.Column("file_sha256", sa.String(64), nullable=False),
    sa.Column("size_bytes", sa.BigInteger, nullable=False),
    sa.Column("source_url", sa.Text),
    sa.Column("external_file_id", sa.String(200)),
    sa.Column("media_type", sa.String(120)),
    sa.Column("published_at", sa.DateTime(timezone=True)),
    sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    sa.CheckConstraint("size_bytes > 0", name="ck_source_files_positive_size"),
    schema="source",
)

source_records = sa.Table(
    "source_records", metadata,
    sa.Column("record_id", sa.String(36), primary_key=True),
    sa.Column("file_id", sa.String(36), sa.ForeignKey("source.source_files.file_id", ondelete="RESTRICT"), nullable=False),
    sa.Column("row_number", sa.Integer, nullable=False),
    sa.Column("raw_payload", JSONB, nullable=False),
    sa.Column("disposition", sa.String(20), nullable=False),
    sa.Column("external_record_id", sa.String(200)),
    sa.Column("source_url", sa.Text),
    sa.Column("published_at", sa.DateTime(timezone=True)),
    sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    sa.Column("extraction_method", sa.String(80)),
    sa.Column("confidence", sa.Numeric(5, 4)),
    sa.Column("mapping_version", sa.String(80)),
    sa.Column("source_version", sa.String(80)),
    sa.Column("original_concept", sa.String(160)),
    sa.Column("original_label", sa.String(300)),
    sa.Column("reported_timezone", sa.String(64)),
    sa.UniqueConstraint("file_id", "row_number", name="uq_source_records_file_row"),
    sa.CheckConstraint("disposition IN ('accepted', 'rejected')", name="ck_source_records_disposition"),
    sa.CheckConstraint("row_number >= 2", name="ck_source_records_row_number"),
    sa.CheckConstraint("confidence IS NULL OR (confidence >= 0 AND confidence <= 1)", name="ck_source_records_confidence"),
    schema="source",
)

quality_issues = sa.Table(
    "data_quality_issues", metadata,
    sa.Column("issue_id", sa.String(36), primary_key=True),
    sa.Column("record_id", sa.String(36), sa.ForeignKey("source.source_records.record_id", ondelete="RESTRICT"), nullable=False),
    sa.Column("severity", sa.String(12), nullable=False),
    sa.Column("issue_code", sa.String(80), nullable=False),
    sa.Column("message", sa.Text, nullable=False),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    sa.CheckConstraint("severity IN ('info', 'warning', 'error')", name="ck_data_quality_issues_severity"),
    schema="source",
)

# Normalized financial observations live in the explicit `financial` schema.
financial_facts = sa.Table(
    "financial_facts", metadata,
    sa.Column("fact_id", sa.String(36), primary_key=True),
    sa.Column("natural_key_sha256", sa.String(64), nullable=False, unique=True),
    sa.Column("company_id", sa.String(100), nullable=False),
    sa.Column("company_name", sa.String(300), nullable=False),
    sa.Column("period_end", sa.Date, nullable=False),
    sa.Column("period_type", sa.String(20), nullable=False),
    sa.Column("metric_name", sa.String(160), nullable=False),
    sa.Column("metric_value", sa.Numeric(28, 8), nullable=False),
    sa.Column("currency", sa.String(3), nullable=True),
    sa.Column("unit", sa.String(60), nullable=False),
    sa.Column("source_id", sa.String(80), sa.ForeignKey("source.data_sources.source_id", ondelete="RESTRICT"), nullable=False),
    sa.Column("source_record_id", sa.String(36), sa.ForeignKey("source.source_records.record_id", ondelete="RESTRICT"), nullable=False),
    sa.Column("source_version", sa.String(80), nullable=False),
    sa.Column("period_kind", sa.String(20), nullable=False, server_default="duration"),
    sa.Column("period_start", sa.Date),
    sa.Column("fiscal_year", sa.Integer),
    sa.Column("fiscal_period", sa.String(8)),
    sa.Column("statement_type", sa.String(20), nullable=False, server_default="other"),
    sa.Column("original_concept", sa.String(160)),
    sa.Column("original_label", sa.String(300)),
    sa.Column("external_record_id", sa.String(200)),
    sa.Column("source_url", sa.Text),
    sa.Column("filed_at", sa.Date),
    sa.Column("published_at", sa.DateTime(timezone=True)),
    sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    sa.Column("reported_timezone", sa.String(64)),
    sa.Column("scale", sa.Integer, nullable=False, server_default="0"),
    sa.Column("extraction_method", sa.String(80)),
    sa.Column("confidence", sa.Numeric(5, 4)),
    sa.Column("mapping_version", sa.String(80)),
    sa.Column("is_synthetic", sa.Boolean, nullable=False, server_default=sa.false()),
    sa.Column("is_delayed", sa.Boolean),
    sa.Column("adjustment_type", sa.String(40)),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    sa.CheckConstraint("period_type IN ('annual', 'quarterly', 'monthly', 'instant', 'other')", name="ck_financial_facts_period_type"),
    sa.CheckConstraint("period_kind IN ('instant', 'duration')", name="ck_financial_facts_period_kind"),
    sa.CheckConstraint("(period_start IS NULL OR period_start <= period_end) AND (period_kind <> 'instant' OR period_start IS NULL)", name="ck_financial_facts_period_range"),
    sa.CheckConstraint("fiscal_year IS NULL OR fiscal_year BETWEEN 1900 AND 2200", name="ck_financial_facts_fiscal_year"),
    sa.CheckConstraint("scale BETWEEN -18 AND 18", name="ck_financial_facts_scale"),
    sa.CheckConstraint("confidence IS NULL OR (confidence >= 0 AND confidence <= 1)", name="ck_financial_facts_confidence"),
    sa.CheckConstraint("statement_type IN ('income_statement', 'balance_sheet', 'cash_flow', 'other')", name="ck_financial_facts_statement_type"),
    sa.CheckConstraint("currency ~ '^[A-Z]{3}$'", name="ck_financial_facts_currency"),
    sa.CheckConstraint("metric_value > '-Infinity'::numeric AND metric_value < 'Infinity'::numeric", name="ck_financial_facts_finite_value"),
    schema="financial",
)

sa.Index("ix_source_runs_status_started", source_runs.c.status, source_runs.c.started_at)
# The UNIQUE(file_id, row_number) constraint already creates its own unique index.
# Do not add a duplicate non-unique index on the same columns.
sa.Index("ix_financial_facts_company_period", financial_facts.c.company_id, financial_facts.c.period_end)
sa.Index("ix_financial_facts_source_metric", financial_facts.c.source_id, financial_facts.c.metric_name)
sa.Index("ix_financial_facts_external_record", financial_facts.c.external_record_id)
sa.Index("ix_source_records_external_record", source_records.c.external_record_id)
