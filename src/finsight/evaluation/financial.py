from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any, Mapping


class FinancialEvaluationError(ValueError):
    pass


def _decimal(value: Any, label: str) -> Decimal:
    if isinstance(value, bool):
        raise FinancialEvaluationError(f"{label} must be a finite decimal value")
    try:
        parsed = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise FinancialEvaluationError(f"{label} must be a finite decimal value") from exc
    if not parsed.is_finite():
        raise FinancialEvaluationError(f"{label} must be finite")
    return parsed


def evaluate_financial_results(
    expected: Mapping[str, Any],
    actual: Mapping[str, Any],
    *,
    absolute_tolerance: Any = "0",
    relative_tolerance: Any = "0",
    expected_units: Mapping[str, str] | None = None,
    actual_units: Mapping[str, str] | None = None,
    expected_periods: Mapping[str, str] | None = None,
    actual_periods: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    if not expected:
        raise FinancialEvaluationError("at least one expected financial result is required")
    abs_tol = _decimal(absolute_tolerance, "absolute_tolerance")
    rel_tol = _decimal(relative_tolerance, "relative_tolerance")
    if abs_tol < 0 or rel_tol < 0:
        raise FinancialEvaluationError("tolerances may not be negative")

    failures: list[str] = []
    matched = 0
    differences: dict[str, str] = {}
    for key, expected_value in expected.items():
        if key not in actual:
            failures.append(f"MISSING_RESULT:{key}")
            continue
        expected_decimal = _decimal(expected_value, f"expected[{key}]")
        actual_decimal = _decimal(actual[key], f"actual[{key}]")
        difference = abs(actual_decimal - expected_decimal)
        limit = max(abs_tol, abs(expected_decimal) * rel_tol)
        differences[key] = str(difference)
        unit_mismatch = expected_units is not None and expected_units.get(key) != (actual_units or {}).get(key)
        period_mismatch = expected_periods is not None and expected_periods.get(key) != (actual_periods or {}).get(key)
        if unit_mismatch:
            failures.append(f"UNIT_MISMATCH:{key}")
        elif period_mismatch:
            failures.append(f"PERIOD_MISMATCH:{key}")
        elif difference <= limit:
            matched += 1
        else:
            failures.append(f"NUMERIC_MISMATCH:{key}")

    for key in set(actual) - set(expected):
        failures.append(f"UNEXPECTED_RESULT:{key}")

    total = len(expected)
    return {
        "passed": not failures,
        "matched": matched,
        "total": total,
        "accuracy": matched / total,
        "differences": differences,
        "failures": sorted(failures),
    }
