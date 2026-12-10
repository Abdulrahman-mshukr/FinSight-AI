"""Add governed Financial RAG document, page, chunk and embedding tables.

Revision ID: 20261204_0003
Revises: 20261201_0002

This migration is prepared for offline review only. It is not executed by Part 08.
The pgvector extension is a prerequisite and is not installed or altered here.
"""
from alembic import op

revision = "20261204_0003"
down_revision = "20261201_0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS documents")
    op.execute("""
        CREATE TABLE documents.documents (
            document_id VARCHAR(36) PRIMARY KEY,
            source_id VARCHAR(80) NOT NULL REFERENCES source.data_sources(source_id) ON DELETE RESTRICT,
            title VARCHAR(500) NOT NULL,
            original_filename VARCHAR(500) NOT NULL,
            media_type VARCHAR(120) NOT NULL,
            file_sha256 VARCHAR(64) NOT NULL,
            size_bytes BIGINT NOT NULL CHECK (size_bytes > 0),
            archived_relative_path TEXT NOT NULL,
            source_url TEXT,
            issuer VARCHAR(300),
            company_id VARCHAR(100),
            ticker VARCHAR(40),
            period VARCHAR(40),
            fiscal_year INTEGER CHECK (fiscal_year IS NULL OR fiscal_year BETWEEN 1900 AND 2200),
            fiscal_period VARCHAR(12),
            currency VARCHAR(3),
            unit VARCHAR(60),
            language VARCHAR(12) NOT NULL,
            is_synthetic BOOLEAN NOT NULL,
            status VARCHAR(20) NOT NULL CHECK (status IN ('pending','parsed','indexed','failed')),
            metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb,
            created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
            CONSTRAINT ck_documents_sha256_length CHECK (length(file_sha256) = 64),
            CONSTRAINT uq_documents_source_file_hash UNIQUE (source_id, file_sha256)
        )
    """)
    op.execute("""
        CREATE TABLE documents.document_pages (
            page_id VARCHAR(36) PRIMARY KEY,
            document_id VARCHAR(36) NOT NULL REFERENCES documents.documents(document_id) ON DELETE RESTRICT,
            page_number INTEGER NOT NULL CHECK (page_number > 0),
            text_content TEXT NOT NULL,
            extraction_method VARCHAR(80) NOT NULL,
            metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb,
            CONSTRAINT uq_document_pages_document_page UNIQUE (document_id, page_number)
        )
    """)
    op.execute("""
        CREATE TABLE documents.document_chunks (
            chunk_id VARCHAR(36) PRIMARY KEY,
            document_id VARCHAR(36) NOT NULL REFERENCES documents.documents(document_id) ON DELETE RESTRICT,
            page_id VARCHAR(36) REFERENCES documents.document_pages(page_id) ON DELETE RESTRICT,
            chunk_index INTEGER NOT NULL CHECK (chunk_index >= 0),
            chunk_type VARCHAR(20) NOT NULL CHECK (chunk_type IN ('text','table')),
            content TEXT NOT NULL,
            content_sha256 VARCHAR(64) NOT NULL CHECK (length(content_sha256) = 64),
            page_number INTEGER NOT NULL CHECK (page_number > 0),
            section VARCHAR(500),
            table_title VARCHAR(500),
            table_headers JSONB NOT NULL DEFAULT '[]'::jsonb,
            contains_prompt_injection BOOLEAN NOT NULL DEFAULT FALSE,
            is_synthetic BOOLEAN NOT NULL,
            metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb,
            CONSTRAINT uq_document_chunks_document_index UNIQUE (document_id, chunk_index)
        )
    """)
    op.execute("""
        CREATE TABLE documents.chunk_embeddings (
            embedding_id VARCHAR(36) PRIMARY KEY,
            chunk_id VARCHAR(36) NOT NULL REFERENCES documents.document_chunks(chunk_id) ON DELETE RESTRICT,
            model_name VARCHAR(200) NOT NULL,
            model_revision VARCHAR(160) NOT NULL,
            dimensions INTEGER NOT NULL CHECK (dimensions BETWEEN 1 AND 4096),
            normalized BOOLEAN NOT NULL,
            chunking_version VARCHAR(80) NOT NULL,
            embedding VECTOR NOT NULL CHECK (vector_dims(embedding) = dimensions),
            created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
            CONSTRAINT uq_chunk_embeddings_model_version UNIQUE (chunk_id, model_name, model_revision, chunking_version)
        )
    """)
    op.execute("CREATE INDEX ix_documents_issuer_period ON documents.documents (issuer, fiscal_year, fiscal_period)")
    op.execute("CREATE INDEX ix_document_chunks_document_page ON documents.document_chunks (document_id, page_number)")
    op.execute("CREATE INDEX ix_document_chunks_fts ON documents.document_chunks USING GIN (to_tsvector('simple', content))")
    # No HNSW/IVFFlat index until bilingual retrieval benchmarking fixes the dimension and profile.


def downgrade() -> None:
    raise RuntimeError(
        "Part 08 downgrade is intentionally blocked: document and evidence tables may contain "
        "retained source records. Use a separately reviewed backup restore or forward migration."
    )
