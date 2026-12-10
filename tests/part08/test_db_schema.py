import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from finsight.rag.db_models import (
    VectorType, chunk_embeddings, document_chunks, document_pages, documents, metadata,
)


def test_rag_schema_has_four_tables():
    assert set(metadata.tables) == {
        "documents.documents", "documents.document_pages",
        "documents.document_chunks", "documents.chunk_embeddings",
    }


def test_embedding_type_compiles_to_unbounded_vector():
    statement = sa.schema.CreateTable(chunk_embeddings).compile(dialect=postgresql.dialect())
    assert "embedding VECTOR NOT NULL" in str(statement)


def test_document_tables_have_unique_page_and_chunk_constraints():
    page_constraints = {constraint.name for constraint in document_pages.constraints}
    chunk_constraints = {constraint.name for constraint in document_chunks.constraints}
    assert "uq_document_pages_document_page" in page_constraints
    assert "uq_document_chunks_document_index" in chunk_constraints


def test_vector_type_validates_dimensions_and_finiteness():
    import pytest
    processor = VectorType(2).bind_processor(postgresql.dialect())
    assert processor([1, 2]) == "[1,2]"
    with pytest.raises(ValueError, match="dimension"):
        processor([1, 2, 3])
    with pytest.raises(ValueError, match="finite"):
        processor([1, float("nan")])
