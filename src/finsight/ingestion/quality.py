from __future__ import annotations

import hashlib
import json
import re
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation, localcontext
from typing import Any

REQUIRED_COLUMNS = (
    "company_id", "company_name", "period_end", "period_type", "metric_name",
    "metric_value", "currency", "unit", "source_id", "source_version",
)
ALLOWED_PERIOD_TYPES = {"annual", "quarterly", "monthly", "instant", "other"}
_CURRENCY_RE = re.compile(r"^[A-Z]{3}$")
_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_FIELD_MAX_LENGTHS = {
    "company_id": 100,
    "company_name": 300,
    "period_type": 20,
    "metric_name": 160,
    "currency": 3,
    "unit": 60,
    "source_id": 80,
    "source_version": 80,
}
_NUMERIC_SCALE = Decimal("0.00000001")
_NUMERIC_ABS_LIMIT = Decimal("1e20")  # NUMERIC(28,8): at most 20 integer digits.


def _issue(code: str, message: str) -> dict[str, str]:
    return {"severity": "error", "issue_code": code, "message": message}


def _canonical_decimal(value: Decimal) -> str:
    if value == 0:
        return "0"
    return format(value.normalize(), "f")


def normalize_record(
    raw: dict[str, Any], row_number: int, expected_source_id: str, is_synthetic: bool | None = None
) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    if not isinstance(raw, dict):
        return None, [_issue("invalid_row", "CSV row must be a mapping of column names to values.")]
    if not isinstance(row_number, int) or row_number < 2:
        return None, [_issue("invalid_row_number", "row_number must be an integer of at least 2.")]

    values: dict[str, str] = {}
    for key in REQUIRED_COLUMNS:
        item = raw.get(key)
        values[key] = "" if item is None else str(item).strip()

    issues: list[dict[str, str]] = []
    # Currency is nullable for non-monetary facts (e.g. shares or unit counts),
    # but the column remains part of the CSV schema for consistent ingestion.
    missing = [key for key in REQUIRED_COLUMNS if not values[key] and key != "currency"]
    if missing:
        issues.append(
            _issue("missing_required_value", f"Missing required value(s): {', '.join(missing)}")
        )

    for field, maximum in _FIELD_MAX_LENGTHS.items():
        if values[field] and len(values[field]) > maximum:
            issues.append(
                _issue(
                    "field_too_long",
                    f"{field} exceeds its maximum database length of {maximum} characters.",
                )
            )

    parsed_date: date | None = None
    if values["period_end"]:
        if not _ISO_DATE_RE.fullmatch(values["period_end"]):
            issues.append(
                _issue("invalid_period_end", "period_end must use the exact ISO format YYYY-MM-DD.")
            )
        else:
            try:
                parsed_date = date.fromisoformat(values["period_end"])
            except ValueError:
                issues.append(
                    _issue("invalid_period_end", "period_end must be a valid calendar date.")
                )

    parsed_value: Decimal | None = None
    if values["metric_value"]:
        try:
            parsed_value = Decimal(values["metric_value"])
            if not parsed_value.is_finite():
                raise InvalidOperation
            with localcontext() as context:
                context.prec = 50
                quantized = parsed_value.quantize(_NUMERIC_SCALE)
            if quantized != parsed_value:
                issues.append(
                    _issue("metric_value_scale_exceeded", "metric_value supports at most 8 decimal places.")
                )
            if abs(parsed_value) >= _NUMERIC_ABS_LIMIT:
                issues.append(
                    _issue("metric_value_precision_exceeded", "metric_value exceeds NUMERIC(28,8) range.")
                )
        except (InvalidOperation, ValueError):
            parsed_value = None
            issues.append(
                _issue("invalid_metric_value", "metric_value must be a finite decimal representable as NUMERIC(28,8).")
            )

    period_type = values["period_type"].lower()
    if period_type and period_type not in ALLOWED_PERIOD_TYPES:
        issues.append(
            _issue("invalid_period_type", "period_type must be annual, quarterly, monthly, instant, or other.")
        )

    currency = values["currency"].upper()
    if currency and not _CURRENCY_RE.fullmatch(currency):
        issues.append(
            _issue("invalid_currency", "currency must be a three-letter ISO-style code.")
        )

    source_id = values["source_id"].lower()
    if source_id and source_id != expected_source_id:
        issues.append(
            _issue(
                "source_id_mismatch",
                "Row source_id does not match the approved source selected for this run.",
            )
        )

    optional: dict[str, Any] = {}
    period_start_text = str(raw.get("period_start") or "").strip()
    period_start = None
    if period_start_text:
        if not _ISO_DATE_RE.fullmatch(period_start_text):
            issues.append(_issue("invalid_period_start", "period_start must use YYYY-MM-DD."))
        else:
            try:
                period_start = date.fromisoformat(period_start_text)
                if parsed_date is not None and period_start > parsed_date:
                    issues.append(_issue("invalid_period_range", "period_start cannot be after period_end."))
            except ValueError:
                issues.append(_issue("invalid_period_start", "period_start must be a valid calendar date."))

    period_kind = str(raw.get("period_kind") or ("instant" if period_type == "instant" else "duration")).strip().lower()
    if period_kind not in {"instant", "duration"}:
        issues.append(_issue("invalid_period_kind", "period_kind must be instant or duration."))
    if period_kind == "instant" and period_start is not None:
        issues.append(_issue("instant_period_start", "Instant observations cannot have period_start."))
    if period_kind == "duration" and period_type == "instant":
        issues.append(_issue("period_kind_mismatch", "period_type instant requires period_kind instant."))

    fiscal_year = None
    fiscal_year_raw = str(raw.get("fiscal_year") or "").strip()
    if fiscal_year_raw:
        try:
            fiscal_year = int(fiscal_year_raw)
            if not 1900 <= fiscal_year <= 2200:
                raise ValueError
        except ValueError:
            issues.append(_issue("invalid_fiscal_year", "fiscal_year must be between 1900 and 2200."))

    fiscal_period = str(raw.get("fiscal_period") or "").strip().upper() or None
    if fiscal_period and not re.fullmatch(r"(?:FY|Q[1-4]|H[12]|M(?:0[1-9]|1[0-2]))", fiscal_period):
        issues.append(_issue("invalid_fiscal_period", "fiscal_period must be FY, Q1-Q4, H1-H2, or M01-M12."))

    scale_raw = str(raw.get("scale") if raw.get("scale") is not None else "0").strip()
    try:
        scale = int(scale_raw)
        if not -18 <= scale <= 18:
            raise ValueError
    except ValueError:
        scale = 0
        issues.append(_issue("invalid_scale", "scale must be an integer between -18 and 18."))

    def parse_timestamp(field: str, default_now: bool = False) -> str | None:
        value = str(raw.get(field) or "").strip()
        if not value and default_now:
            return datetime.now(timezone.utc).isoformat()
        if not value:
            return None
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                raise ValueError
            return parsed.astimezone(timezone.utc).isoformat()
        except ValueError:
            issues.append(_issue(f"invalid_{field}", f"{field} must be an ISO-8601 timestamp with timezone."))
            return None

    published_at = parse_timestamp("published_at")
    observed_at = parse_timestamp("observed_at", default_now=True)
    updated_at = parse_timestamp("updated_at")
    filed_at_text = str(raw.get("filed_at") or "").strip()
    filed_at = None
    if filed_at_text:
        if not _ISO_DATE_RE.fullmatch(filed_at_text):
            issues.append(_issue("invalid_filed_at", "filed_at must use YYYY-MM-DD."))
        else:
            try:
                filed_at = date.fromisoformat(filed_at_text).isoformat()
            except ValueError:
                issues.append(_issue("invalid_filed_at", "filed_at must be a valid calendar date."))
    confidence_text = str(raw.get("confidence") or "").strip()
    confidence = None
    if confidence_text:
        try:
            confidence = Decimal(confidence_text)
            if not confidence.is_finite() or not Decimal("0") <= confidence <= Decimal("1"):
                raise InvalidOperation
        except (InvalidOperation, ValueError):
            issues.append(_issue("invalid_confidence", "confidence must be a finite decimal between 0 and 1."))
            confidence = None

    boolean_fields = {"is_synthetic": False, "is_delayed": None}
    for field, default in boolean_fields.items():
        value = raw.get(field)
        if value is None or str(value).strip() == "":
            optional[field] = default
        elif isinstance(value, bool):
            optional[field] = value
        elif str(value).strip().lower() in {"true", "1", "yes"}:
            optional[field] = True
        elif str(value).strip().lower() in {"false", "0", "no"}:
            optional[field] = False
        else:
            issues.append(_issue(f"invalid_{field}", f"{field} must be true or false."))
            optional[field] = default

    statement_type = str(raw.get("statement_type") or "other").strip().lower()
    if statement_type not in {"income_statement", "balance_sheet", "cash_flow", "other"}:
        issues.append(_issue("invalid_statement_type", "statement_type must be income_statement, balance_sheet, cash_flow, or other."))

    provenance_limits = {"external_record_id": 200, "original_concept": 160, "original_label": 300,
                         "reported_timezone": 64, "extraction_method": 80, "mapping_version": 80}
    for field, maximum in provenance_limits.items():
        value = str(raw.get(field) or "").strip()
        if len(value) > maximum:
            issues.append(_issue("field_too_long", f"{field} exceeds {maximum} characters."))
        optional[field] = value or None
    source_url = str(raw.get("source_url") or "").strip() or None
    if source_url and len(source_url) > 4000:
        issues.append(_issue("field_too_long", "source_url exceeds 4000 characters."))

    if issues:
        return None, issues

    assert parsed_date is not None
    assert parsed_value is not None
    raw_payload = {str(key): (value if isinstance(value, (str, int, float, bool)) or value is None else str(value))
                   for key, value in raw.items()}
    normalized = {
        "row_number": row_number,
        "company_id": values["company_id"],
        "company_name": values["company_name"],
        "period_end": parsed_date.isoformat(),
        "period_start": period_start.isoformat() if period_start else None,
        "period_kind": period_kind,
        "period_type": period_type,
        "fiscal_year": fiscal_year,
        "fiscal_period": fiscal_period,
        "statement_type": statement_type,
        "metric_name": values["metric_name"],
        "metric_value": _canonical_decimal(parsed_value),
        "currency": currency,
        "unit": values["unit"],
        "scale": scale,
        "source_id": source_id,
        "source_version": values["source_version"],
        "published_at": published_at,
        "filed_at": filed_at,
        "updated_at": updated_at,
        "observed_at": observed_at,
        "source_url": source_url,
        "confidence": str(confidence) if confidence is not None else None,
        "extraction_method": optional["extraction_method"] or "csv-import",
        "mapping_version": optional["mapping_version"] or "1",
        "external_record_id": optional["external_record_id"],
        "original_concept": optional["original_concept"],
        "original_label": optional["original_label"] or values["metric_name"],
        "reported_timezone": optional["reported_timezone"],
        "is_synthetic": bool(is_synthetic) if is_synthetic is not None else bool(optional["is_synthetic"]),
        "is_delayed": optional["is_delayed"],
        "adjustment_type": str(raw.get("adjustment_type") or "").strip() or None,
        "raw_payload": raw_payload,
    }

    # JSON-array encoding avoids ambiguity caused by delimiter characters inside values.
    natural_key_parts = [
        normalized["source_id"], normalized["source_version"], normalized["company_id"],
        normalized["period_start"], normalized["period_end"], normalized["period_kind"],
        normalized["period_type"], normalized["fiscal_year"], normalized["fiscal_period"],
        normalized["metric_name"], normalized["currency"], normalized["unit"],
    ]
    key_material = json.dumps(
        natural_key_parts, ensure_ascii=False, separators=(",", ":")
    )
    normalized["natural_key_sha256"] = hashlib.sha256(
        key_material.encode("utf-8")
    ).hexdigest()
    return normalized, []


def json_line(value: dict[str, Any]) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
