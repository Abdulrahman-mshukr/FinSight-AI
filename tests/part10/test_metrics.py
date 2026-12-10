import pytest

from finsight.evaluation.metrics import (
    MetricInputError, accuracy, macro_average, mean_reciprocal_rank,
    percentile, precision_recall_at_k, reciprocal_rank, safe_ratio,
)


def test_precision_recall_at_k():
    assert precision_recall_at_k(["a", "x", "b"], ["a", "b"], 2) == {"precision": 0.5, "recall": 0.5}


def test_precision_recall_full_list():
    assert precision_recall_at_k(["a", "x", "b"], ["a", "b"]) == {"precision": pytest.approx(2/3), "recall": 1.0}


def test_reciprocal_rank_first_hit():
    assert reciprocal_rank(["a", "b"], ["a"]) == 1.0


def test_reciprocal_rank_second_hit():
    assert reciprocal_rank(["x", "b"], ["b"]) == 0.5


def test_reciprocal_rank_no_hit():
    assert reciprocal_rank(["x"], ["b"]) == 0.0


def test_reciprocal_rank_empty_expected():
    assert reciprocal_rank(["x"], []) == 0.0


def test_duplicate_retrieval_ids_rejected():
    with pytest.raises(MetricInputError, match="unique"):
        precision_recall_at_k(["a", "a"], ["a"])


def test_k_must_be_positive():
    with pytest.raises(MetricInputError, match="at least one"):
        precision_recall_at_k(["a"], ["a"], 0)


def test_macro_mrr():
    assert mean_reciprocal_rank([1.0, 0.5, 0.0]) == 0.5


def test_macro_mrr_requires_rows():
    with pytest.raises(MetricInputError):
        mean_reciprocal_rank([])


def test_accuracy():
    assert accuracy(8, 10) == 0.8


def test_accuracy_rejects_inconsistent_counts():
    with pytest.raises(MetricInputError):
        accuracy(4, 3)


def test_zero_denominator_is_explicit():
    assert safe_ratio(0, 0, zero_division=1.0) == 1.0


def test_percentile_nearest_rank():
    assert percentile([10, 20, 30, 40], 95) == 40


def test_percentile_empty_is_none():
    assert percentile([], 95) is None


def test_percentile_invalid_range():
    with pytest.raises(MetricInputError):
        percentile([1], 101)


def test_macro_average_skips_unmeasured_values():
    assert macro_average([{"x": 1.0, "y": None}, {"x": 0.5, "y": 0.8}]) == {"x": 0.75, "y": 0.8}
