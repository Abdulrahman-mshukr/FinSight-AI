from __future__ import annotations

import math
from collections.abc import Iterable, Sequence


class MetricInputError(ValueError):
    pass


def safe_ratio(numerator: float, denominator: float, *, zero_division: float = 0.0) -> float:
    if denominator == 0:
        return float(zero_division)
    value = float(numerator) / float(denominator)
    if not math.isfinite(value):
        raise MetricInputError("metric inputs must produce a finite result")
    return value


def precision_recall_at_k(retrieved_ids: Sequence[str], relevant_ids: Iterable[str], k: int | None = None) -> dict[str, float]:
    if len(set(retrieved_ids)) != len(retrieved_ids):
        raise MetricInputError("retrieved identifiers must be unique")
    relevant = set(relevant_ids)
    selected = list(retrieved_ids[:k] if k is not None else retrieved_ids)
    if k is not None and k < 1:
        raise MetricInputError("k must be at least one")
    hits = sum(1 for item in selected if item in relevant)
    precision = safe_ratio(hits, len(selected))
    recall = safe_ratio(hits, len(relevant), zero_division=1.0 if not selected else 0.0)
    return {"precision": precision, "recall": recall}


def reciprocal_rank(retrieved_ids: Sequence[str], relevant_ids: Iterable[str]) -> float:
    relevant = set(relevant_ids)
    if not relevant:
        return 0.0
    for rank, identifier in enumerate(retrieved_ids, start=1):
        if identifier in relevant:
            return 1.0 / rank
    return 0.0


def mean_reciprocal_rank(rank_values: Sequence[float]) -> float:
    if not rank_values:
        raise MetricInputError("at least one reciprocal-rank value is required")
    if any(not math.isfinite(float(value)) or not 0 <= float(value) <= 1 for value in rank_values):
        raise MetricInputError("reciprocal-rank values must be finite and in [0, 1]")
    return sum(float(value) for value in rank_values) / len(rank_values)


def accuracy(correct: int, total: int) -> float:
    if correct < 0 or total < 0 or correct > total:
        raise MetricInputError("accuracy counts are inconsistent")
    return safe_ratio(correct, total, zero_division=1.0 if total == 0 else 0.0)


def percentile(values: Sequence[float], percentile_value: float) -> float | None:
    if not 0 <= percentile_value <= 100:
        raise MetricInputError("percentile_value must be in [0, 100]")
    if not values:
        return None
    clean = sorted(float(value) for value in values)
    if any(not math.isfinite(value) for value in clean):
        raise MetricInputError("percentile inputs must be finite")
    # Nearest-rank definition: rank = ceil(p * n), bounded to [1, n].
    import math as _math
    rank = max(1, min(len(clean), int(_math.ceil((percentile_value / 100.0) * len(clean)))))
    return clean[rank - 1]


def macro_average(metric_rows: Sequence[dict[str, float | None]]) -> dict[str, float]:
    keys = sorted({key for row in metric_rows for key, value in row.items() if value is not None})
    result: dict[str, float] = {}
    for key in keys:
        values = [float(row[key]) for row in metric_rows if row.get(key) is not None]
        result[key] = sum(values) / len(values)
    return result
