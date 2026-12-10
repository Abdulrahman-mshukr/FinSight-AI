from __future__ import annotations

import math
import re
from collections import Counter
from typing import Iterable, Mapping, Sequence

from .contracts import FinancialChunk, RankedChunk

_TOKEN_RE = re.compile(r"[\w]+", re.UNICODE)


def _tokens(text: str) -> list[str]:
    return [token.casefold() for token in _TOKEN_RE.findall(text)]


def _matches_filters(chunk: FinancialChunk, filters: Mapping[str, object] | None) -> bool:
    if not filters:
        return True
    allowed = {
        "issuer": chunk.issuer, "company_id": chunk.company_id,
        "fiscal_year": chunk.fiscal_year, "fiscal_period": chunk.fiscal_period,
        "currency": chunk.currency, "unit": chunk.unit,
        "document_id": chunk.document_id, "is_synthetic": chunk.is_synthetic,
    }
    for key, expected in filters.items():
        if key not in allowed:
            raise ValueError(f"Unsupported retrieval metadata filter: {key}")
        actual = allowed[key]
        if isinstance(actual, str) and isinstance(expected, str):
            if actual.casefold() != expected.casefold():
                return False
        elif actual != expected:
            return False
    return True


def lexical_search(
    chunks: Iterable[FinancialChunk], query: str, *, top_k: int = 10,
    metadata_filters: Mapping[str, object] | None = None,
) -> list[RankedChunk]:
    if not query.strip() or top_k < 1:
        return []
    query_tokens = _tokens(query)
    if not query_tokens:
        return []
    query_counts = Counter(query_tokens)
    scored: list[tuple[float, FinancialChunk]] = []
    for chunk in chunks:
        if not _matches_filters(chunk, metadata_filters):
            continue
        terms = Counter(_tokens(chunk.content))
        overlap = sum(min(count, terms.get(token, 0)) for token, count in query_counts.items())
        if overlap:
            density = overlap / max(1, sum(terms.values()))
            score = float(overlap) + density
            scored.append((score, chunk))
    scored.sort(key=lambda item: (-item[0], item[1].chunk_id))
    return [RankedChunk(chunk=chunk, score=score, lexical_rank=index)
            for index, (score, chunk) in enumerate(scored[:top_k], 1)]


def cosine_similarity(left: Sequence[float], right: Sequence[float]) -> float:
    if not left or len(left) != len(right):
        raise ValueError("vectors must be non-empty and have identical dimensions")
    a = [float(value) for value in left]
    b = [float(value) for value in right]
    if any(not math.isfinite(value) for value in a + b):
        raise ValueError("vectors must contain only finite values")
    norm_a = math.sqrt(sum(value * value for value in a))
    norm_b = math.sqrt(sum(value * value for value in b))
    if norm_a == 0 or norm_b == 0:
        raise ValueError("zero vectors cannot be compared with cosine similarity")
    return sum(x * y for x, y in zip(a, b)) / (norm_a * norm_b)


def vector_search(
    chunks: Iterable[FinancialChunk], query_vector: Sequence[float],
    embeddings: Mapping[str, Sequence[float]], *, top_k: int = 10,
    metadata_filters: Mapping[str, object] | None = None,
) -> list[RankedChunk]:
    if top_k < 1:
        return []
    scored: list[tuple[float, FinancialChunk]] = []
    for chunk in chunks:
        if not _matches_filters(chunk, metadata_filters):
            continue
        vector = embeddings.get(chunk.chunk_id)
        if vector is None:
            continue
        score = cosine_similarity(query_vector, vector)
        scored.append((score, chunk))
    scored.sort(key=lambda item: (-item[0], item[1].chunk_id))
    return [RankedChunk(chunk=chunk, score=score, vector_rank=index)
            for index, (score, chunk) in enumerate(scored[:top_k], 1)]


def reciprocal_rank_fusion(
    rankings: Sequence[Sequence[RankedChunk]], *, rrf_k: int = 60, top_k: int = 10,
) -> list[RankedChunk]:
    if rrf_k < 1 or top_k < 1:
        raise ValueError("rrf_k and top_k must be positive")
    chunks: dict[str, FinancialChunk] = {}
    scores: dict[str, float] = {}
    lexical_ranks: dict[str, int] = {}
    vector_ranks: dict[str, int] = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, 1):
            key = item.chunk.chunk_id
            chunks[key] = item.chunk
            scores[key] = scores.get(key, 0.0) + 1.0 / (rrf_k + rank)
            if item.lexical_rank is not None:
                lexical_ranks[key] = item.lexical_rank
            if item.vector_rank is not None:
                vector_ranks[key] = item.vector_rank
    ordered = sorted(scores, key=lambda key: (-scores[key], key))[:top_k]
    return [RankedChunk(
        chunk=chunks[key], score=scores[key],
        lexical_rank=lexical_ranks.get(key), vector_rank=vector_ranks.get(key),
    ) for key in ordered]


def hybrid_retrieve(
    chunks: Iterable[FinancialChunk], query: str, query_vector: Sequence[float],
    embeddings: Mapping[str, Sequence[float]], *, top_k: int = 8,
    metadata_filters: Mapping[str, object] | None = None, rrf_k: int = 60,
) -> list[RankedChunk]:
    candidates = tuple(chunks)
    lexical = lexical_search(candidates, query, top_k=max(top_k * 3, top_k), metadata_filters=metadata_filters)
    semantic = vector_search(candidates, query_vector, embeddings, top_k=max(top_k * 3, top_k), metadata_filters=metadata_filters)
    return reciprocal_rank_fusion((lexical, semantic), rrf_k=rrf_k, top_k=top_k)


def postgres_hybrid_sql() -> dict[str, str]:
    """Return parameterized PostgreSQL query templates; this function never connects."""
    return {
        "lexical": (
            "SELECT c.chunk_id, c.document_id, c.page_id, c.content, "
            "ts_rank_cd(to_tsvector('simple', c.content), plainto_tsquery('simple', :query)) AS score "
            "FROM documents.document_chunks AS c "
            "JOIN documents.documents AS d ON d.document_id = c.document_id "
            "WHERE to_tsvector('simple', c.content) @@ plainto_tsquery('simple', :query) "
            "AND (:issuer IS NULL OR d.issuer = :issuer) "
            "AND (:fiscal_year IS NULL OR d.fiscal_year = :fiscal_year) "
            "ORDER BY score DESC, c.chunk_id LIMIT :limit"
        ),
        "semantic": (
            "SELECT c.chunk_id, c.document_id, c.page_id, c.content, "
            "(e.embedding <=> CAST(:query_embedding AS vector)) AS distance "
            "FROM documents.chunk_embeddings AS e "
            "JOIN documents.document_chunks AS c ON c.chunk_id = e.chunk_id "
            "JOIN documents.documents AS d ON d.document_id = c.document_id "
            "WHERE e.model_name = :model_name AND e.model_revision = :model_revision "
            "AND (:issuer IS NULL OR d.issuer = :issuer) "
            "AND (:fiscal_year IS NULL OR d.fiscal_year = :fiscal_year) "
            "ORDER BY distance, c.chunk_id LIMIT :limit"
        ),
    }
