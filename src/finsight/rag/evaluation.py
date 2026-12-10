from __future__ import annotations

from collections.abc import Iterable, Sequence


class RagEvaluationError(ValueError):
    pass


def retrieval_precision_recall(retrieved_ids: Sequence[str], expected_ids: Iterable[str]) -> dict[str, float]:
    expected = set(expected_ids)
    retrieved = list(retrieved_ids)
    if len(set(retrieved)) != len(retrieved):
        raise RagEvaluationError("retrieved chunk identifiers must be unique")
    relevant = sum(1 for item in retrieved if item in expected)
    precision = relevant / len(retrieved) if retrieved else 0.0
    recall = relevant / len(expected) if expected else (1.0 if not retrieved else 0.0)
    return {"precision": precision, "recall": recall}


def reciprocal_rank(retrieved_ids: Sequence[str], expected_ids: Iterable[str]) -> float:
    expected = set(expected_ids)
    if not expected:
        return 0.0
    for rank, identifier in enumerate(retrieved_ids, 1):
        if identifier in expected:
            return 1.0 / rank
    return 0.0


def citation_accuracy(cited_ids: Sequence[str], retrieved_ids: Iterable[str]) -> float:
    cited = list(cited_ids)
    retrieved = set(retrieved_ids)
    if not cited:
        return 0.0
    if len(set(cited)) != len(cited):
        raise RagEvaluationError("citation identifiers must be unique")
    return sum(1 for item in cited if item in retrieved) / len(cited)


def evaluate_retrieval_cases(cases: Sequence[dict], search_fn) -> dict[str, float | int]:
    if not cases:
        raise RagEvaluationError("at least one golden case is required")
    precision_values: list[float] = []
    recall_values: list[float] = []
    rr_values: list[float] = []
    for case in cases:
        query = case.get("query")
        expected = case.get("expected_chunk_ids")
        if not isinstance(query, str) or not query.strip() or not isinstance(expected, list):
            raise RagEvaluationError("each case requires a query and expected_chunk_ids list")
        actual = list(search_fn(query))
        metrics = retrieval_precision_recall(actual, expected)
        precision_values.append(metrics["precision"])
        recall_values.append(metrics["recall"])
        rr_values.append(reciprocal_rank(actual, expected))
    return {
        "case_count": len(cases),
        "precision_at_returned": sum(precision_values) / len(precision_values),
        "recall_at_returned": sum(recall_values) / len(recall_values),
        "mean_reciprocal_rank": sum(rr_values) / len(rr_values),
    }
