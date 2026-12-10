from __future__ import annotations

import math
from typing import Any

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.types import UserDefinedType


class VectorType(UserDefinedType):
    """Small PostgreSQL VECTOR type adapter; pgvector extension must pre-exist."""
    cache_ok = True

    def __init__(self, dimensions: int | None = None) -> None:
        if dimensions is not None and dimensions < 1:
            raise ValueError("dimensions must be positive")
        self.dimensions = dimensions

    def get_col_spec(self, **kw: Any) -> str:
        return "VECTOR" if self.dimensions is None else f"VECTOR({self.dimensions})"

    def bind_processor(self, dialect: Any):
        def process(value: Any) -> str | None:
            if value is None:
                return None
            values = [float(item) for item in value]
            if not values or any(not math.isfinite(item) for item in values):
                raise ValueError("VECTOR values must be non-empty and finite")
            if self.dimensions is not None and len(values) != self.dimensions:
                raise ValueError("VECTOR dimension mismatch")
            return "[" + ",".join(format(item, ".17g") for item in values) + "]"
        return process

    def result_processor(self, dialect: Any, coltype: Any):
        def process(value: Any):
            if value is None or isinstance(value, list):
                return value
            text = str(value).strip().strip("[]")
            return [float(item) for item in text.split(",") if item.strip()]
        return process


metadata = sa.MetaData()

documents = sa.Table(
    "documents", metadata,
    sa.Column("document_id", sa.String(36), primary_key=True),
    sa.Column("source_id", sa.String(80), nullable=False),
    sa.Column("title", sa.String(500), nullable=False),
    sa.Column("original_filename", sa.String(500), nullable=False),
    sa.Column("media_type", sa.String(120), nullable=False),
    sa.Column("file_sha256", sa.String(64), nullable=False),
    sa.Column("size_bytes", sa.BigInteger, nullable=False),
    sa.Column("archived_relative_path", sa.Text, nullable=False),
    sa.Column("source_url", sa.Text),
    sa.Column("issuer", sa.String(300)),
    sa.Column("company_id", sa.String(100)),
    sa.Column("ticker", sa.String(40)),
    sa.Column("period", sa.String(40)),
    sa.Column("fiscal_year", sa.Integer),
    sa.Column("fiscal_period", sa.String(12)),
    sa.Column("currency", sa.String(3)),
    sa.Column("unit", sa.String(60)),
    sa.Column("language", sa.String(12), nullable=False),
    sa.Column("is_synthetic", sa.Boolean, nullable=False),
    sa.Column("status", sa.String(20), nullable=False),
    sa.Column("metadata_json", JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    sa.UniqueConstraint("source_id", "file_sha256", name="uq_documents_source_file_hash"),
    sa.CheckConstraint("length(file_sha256) = 64", name="ck_documents_sha256_length"),
    sa.CheckConstraint("size_bytes > 0", name="ck_documents_positive_size"),
    sa.CheckConstraint("status IN ('pending', 'parsed', 'indexed', 'failed')", name="ck_documents_status"),
    schema="documents",
)

document_pages = sa.Table(
    "document_pages", metadata,
    sa.Column("page_id", sa.String(36), primary_key=True),
    sa.Column("document_id", sa.String(36), sa.ForeignKey("documents.documents.document_id", ondelete="RESTRICT"), nullable=False),
    sa.Column("page_number", sa.Integer, nullable=False),
    sa.Column("text_content", sa.Text, nullable=False),
    sa.Column("extraction_method", sa.String(80), nullable=False),
    sa.Column("metadata_json", JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
    sa.UniqueConstraint("document_id", "page_number", name="uq_document_pages_document_page"),
    sa.CheckConstraint("page_number > 0", name="ck_document_pages_positive_number"),
    schema="documents",
)

document_chunks = sa.Table(
    "document_chunks", metadata,
    sa.Column("chunk_id", sa.String(36), primary_key=True),
    sa.Column("document_id", sa.String(36), sa.ForeignKey("documents.documents.document_id", ondelete="RESTRICT"), nullable=False),
    sa.Column("page_id", sa.String(36), sa.ForeignKey("documents.document_pages.page_id", ondelete="RESTRICT")),
    sa.Column("chunk_index", sa.Integer, nullable=False),
    sa.Column("chunk_type", sa.String(20), nullable=False),
    sa.Column("content", sa.Text, nullable=False),
    sa.Column("content_sha256", sa.String(64), nullable=False),
    sa.Column("page_number", sa.Integer, nullable=False),
    sa.Column("section", sa.String(500)),
    sa.Column("table_title", sa.String(500)),
    sa.Column("table_headers", JSONB, nullable=False, server_default=sa.text("'[]'::jsonb")),
    sa.Column("contains_prompt_injection", sa.Boolean, nullable=False, server_default=sa.false()),
    sa.Column("is_synthetic", sa.Boolean, nullable=False),
    sa.Column("metadata_json", JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
    sa.UniqueConstraint("document_id", "chunk_index", name="uq_document_chunks_document_index"),
    sa.CheckConstraint("chunk_index >= 0 AND page_number > 0", name="ck_document_chunks_positions"),
    sa.CheckConstraint("chunk_type IN ('text', 'table')", name="ck_document_chunks_type"),
    schema="documents",
)

chunk_embeddings = sa.Table(
    "chunk_embeddings", metadata,
    sa.Column("embedding_id", sa.String(36), primary_key=True),
    sa.Column("chunk_id", sa.String(36), sa.ForeignKey("documents.document_chunks.chunk_id", ondelete="RESTRICT"), nullable=False),
    sa.Column("model_name", sa.String(200), nullable=False),
    sa.Column("model_revision", sa.String(160), nullable=False),
    sa.Column("dimensions", sa.Integer, nullable=False),
    sa.Column("normalized", sa.Boolean, nullable=False),
    sa.Column("chunking_version", sa.String(80), nullable=False),
    sa.Column("embedding", VectorType(), nullable=False),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    sa.UniqueConstraint("chunk_id", "model_name", "model_revision", "chunking_version", name="uq_chunk_embeddings_model_version"),
    sa.CheckConstraint("dimensions BETWEEN 1 AND 4096", name="ck_chunk_embeddings_dimensions"),
    sa.CheckConstraint("vector_dims(embedding) = dimensions", name="ck_chunk_embeddings_vector_dimension"),
    schema="documents",
)
