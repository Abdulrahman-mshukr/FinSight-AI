import pytest

from finsight.rag.retrieval import (
    cosine_similarity, hybrid_retrieve, lexical_search, postgres_hybrid_sql,
    reciprocal_rank_fusion, vector_search,
)
from finsight.rag.contracts import RankedChunk


def test_lexical_search_finds_matching_financial_chunk(sample_chunks):
    results = lexical_search(sample_chunks, "Revenue 2025")
    assert results
    assert results[0].chunk.chunk_id in {"chunk-1", "chunk-2"}


def test_metadata_filter_is_applied(sample_chunks):
    results = lexical_search(sample_chunks, "Revenue", metadata_filters={"issuer": "Example Holdings"})
    assert len(results) == 2
    assert lexical_search(sample_chunks, "Revenue", metadata_filters={"issuer": "Other"}) == []


def test_unknown_metadata_filter_is_rejected(sample_chunks):
    with pytest.raises(ValueError, match="Unsupported"):
        lexical_search(sample_chunks, "Revenue", metadata_filters={"password": "x"})


def test_cosine_similarity_identical_vector():
    assert cosine_similarity([1, 0], [1, 0]) == pytest.approx(1.0)


def test_cosine_similarity_rejects_zero_vector():
    with pytest.raises(ValueError, match="zero"):
        cosine_similarity([0, 0], [1, 0])


def test_vector_search_orders_by_similarity(sample_chunks):
    vectors = {"chunk-1": [1, 0], "chunk-2": [0, 1]}
    results = vector_search(sample_chunks, [1, 0], vectors)
    assert results[0].chunk.chunk_id == "chunk-1"


def test_rrf_combines_rankings(sample_chunks):
    left = [RankedChunk(sample_chunks[0], 1.0, lexical_rank=1)]
    right = [RankedChunk(sample_chunks[1], 1.0, vector_rank=1), RankedChunk(sample_chunks[0], 0.5, vector_rank=2)]
    results = reciprocal_rank_fusion((left, right))
    assert results[0].chunk.chunk_id == "chunk-1"


def test_hybrid_retrieval_returns_ranked_evidence(sample_chunks):
    vectors = {"chunk-1": [1, 0], "chunk-2": [0.9, 0.1]}
    results = hybrid_retrieve(sample_chunks, "Revenue FY2025", [1, 0], vectors, top_k=2)
    assert len(results) == 2


def test_postgres_queries_are_parameterized_and_read_only():
    sql = postgres_hybrid_sql()
    assert ":query" in sql["lexical"]
    assert "plainto_tsquery" in sql["lexical"]
    assert "<=>" in sql["semantic"]
    assert "DROP" not in sql["lexical"].upper()
