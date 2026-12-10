import pytest

from finsight.rag.evaluation import (
    RagEvaluationError, citation_accuracy, evaluate_retrieval_cases,
    reciprocal_rank, retrieval_precision_recall,
)


def test_precision_and_recall():
    result = retrieval_precision_recall(["a", "x", "b"], ["a", "b"])
    assert result == {"precision": pytest.approx(2 / 3), "recall": 1.0}


def test_reciprocal_rank():
    assert reciprocal_rank(["x", "b", "a"], ["a", "b"]) == pytest.approx(0.5)


def test_citation_accuracy():
    assert citation_accuracy(["a", "b"], ["a", "x"]) == 0.5


def test_duplicate_retrieval_ids_are_rejected():
    with pytest.raises(RagEvaluationError, match="unique"):
        retrieval_precision_recall(["a", "a"], ["a"])


def test_golden_case_harness():
    cases = [{"query": "revenue", "expected_chunk_ids": ["a"]},
             {"query": "cash", "expected_chunk_ids": ["b"]}]
    result = evaluate_retrieval_cases(cases, lambda query: ["a"] if query == "revenue" else ["b"])
    assert result["case_count"] == 2
    assert result["mean_reciprocal_rank"] == 1.0
