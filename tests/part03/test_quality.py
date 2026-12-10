from __future__ import annotations

from finsight.ingestion.quality import normalize_record


VALID = {
    "company_id": "SYN001", "company_name": "Synthetic One", "period_end": "2024-12-31",
    "period_type": "annual", "metric_name": "revenue", "metric_value": "1250.50",
    "currency": "sar", "unit": "million", "source_id": "synthetic-demo", "source_version": "1",
}


def codes_for(row):
    normalized, issues = normalize_record(row, 2, "synthetic-demo")
    assert normalized is None
    return {item["issue_code"] for item in issues}


def test_valid_row_normalizes_decimal_and_currency():
    normalized, issues = normalize_record(VALID, 2, "synthetic-demo")
    assert not issues
    assert normalized is not None
    assert normalized["metric_value"] == "1250.5"
    assert normalized["currency"] == "SAR"
    assert len(normalized["natural_key_sha256"]) == 64


def test_invalid_calendar_date_is_rejected():
    assert "invalid_period_end" in codes_for({**VALID, "period_end": "2024-02-30"})


def test_non_iso_date_shape_is_rejected():
    assert "invalid_period_end" in codes_for({**VALID, "period_end": "20241231"})


def test_non_finite_decimal_is_rejected():
    assert "invalid_metric_value" in codes_for({**VALID, "metric_value": "NaN"})
    assert "invalid_metric_value" in codes_for({**VALID, "metric_value": "Infinity"})


def test_decimal_scale_over_eight_is_rejected():
    assert "metric_value_scale_exceeded" in codes_for({**VALID, "metric_value": "1.123456789"})


def test_decimal_integer_precision_over_twenty_is_rejected():
    assert "metric_value_precision_exceeded" in codes_for({**VALID, "metric_value": "100000000000000000000"})


def test_missing_required_value_is_rejected():
    assert "missing_required_value" in codes_for({**VALID, "company_name": ""})


def test_database_field_length_is_enforced():
    assert "field_too_long" in codes_for({**VALID, "company_name": "X" * 301})


def test_period_currency_and_source_are_checked():
    codes = codes_for({**VALID, "period_type": "weekly", "currency": "US", "source_id": "other"})
    assert {"invalid_period_type", "invalid_currency", "source_id_mismatch"}.issubset(codes)


def test_natural_key_encoding_does_not_collide_on_delimiters():
    first, first_issues = normalize_record({**VALID, "company_id": "A|B", "metric_name": "C"}, 2, "synthetic-demo")
    second, second_issues = normalize_record({**VALID, "company_id": "A", "metric_name": "B|C"}, 2, "synthetic-demo")
    assert not first_issues and not second_issues
    assert first is not None and second is not None
    assert first["natural_key_sha256"] != second["natural_key_sha256"]
