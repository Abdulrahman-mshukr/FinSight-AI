from __future__ import annotations
from decimal import ROUND_HALF_EVEN

from dataclasses import asdict, dataclass, field, is_dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, localcontext
from typing import Any, Mapping


class AnalyticsInputError(ValueError):
    """Raised when canonical financial facts cannot be analysed safely."""


_ALLOWED_PERIOD_TYPES = {"annual", "quarterly", "monthly", "instant", "other"}
_ALLOWED_PERIOD_KINDS = {"instant", "duration"}
_ALLOWED_STATEMENTS = {"income_statement", "balance_sheet", "cash_flow", "other"}


def _parse_date(value: Any, field_name: str, *, required: bool = False) -> date | None:
    if value in (None, ""):
        if required:
            raise AnalyticsInputError(f"{field_name} is required")
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value))
    except (TypeError, ValueError) as exc:
        raise AnalyticsInputError(f"{field_name} must be an ISO YYYY-MM-DD date") from exc


def _parse_decimal(value: Any, field_name: str) -> Decimal:
    if isinstance(value, float):
        raise AnalyticsInputError(f"{field_name} must not be supplied as a binary float; use Decimal or a decimal string")
    if isinstance(value, Decimal):
        result = value
    else:
        try:
            result = Decimal(str(value))
        except (InvalidOperation, ValueError, TypeError) as exc:
            raise AnalyticsInputError(f"{field_name} must be a decimal value") from exc
    if not result.is_finite():
        raise AnalyticsInputError(f"{field_name} must be finite")
    return result


def _parse_optional_int(value: Any, field_name: str) -> int | None:
    if value in (None, ""):
        return None
    try:
        result = int(value)
    except (TypeError, ValueError) as exc:
        raise AnalyticsInputError(f"{field_name} must be an integer") from exc
    return result


def _as_mapping(record: Any) -> Mapping[str, Any]:
    if isinstance(record, Mapping):
        return record
    # The Part 03 FinancialFact is a frozen dataclass; asdict also converts its
    # nested Provenance dataclass into a safe mapping without inspecting methods.
    if is_dataclass(record) and not isinstance(record, type):
        values = asdict(record)
        provenance = values.get("provenance")
        if isinstance(provenance, Mapping):
            values["source_id"] = provenance.get("source_id")
            values["source_uri"] = provenance.get("source_uri")
            values["external_record_id"] = provenance.get("external_record_id")
            values["original_label"] = provenance.get("original_label")
            values["is_synthetic"] = provenance.get("is_synthetic", False)
            values["mapping_version"] = provenance.get("mapping_version", "1")
        return values
    raise AnalyticsInputError("Each input row must be a Part 03 FinancialFact or a processed JSON object")


@dataclass(frozen=True, slots=True)
class FinancialFactRecord:
    """Immutable adapter for a Part 03 canonical financial fact.

    `reported_value` and `scale` preserve the source representation. `base_value`
    is calculated on demand and does not mutate or replace the source fact.
    """

    company_id: str
    company_name: str
    metric_name: str
    reported_value: Decimal
    currency: str | None
    unit: str
    period_kind: str
    period_type: str
    period_start: date | None
    period_end: date
    fiscal_year: int | None
    fiscal_period: str | None
    scale: int
    statement_type: str
    source_id: str
    source_version: str
    external_record_id: str | None = None
    original_concept: str | None = None
    original_label: str | None = None
    source_uri: str | None = None
    mapping_version: str = "1"
    is_synthetic: bool = False

    @classmethod
    def from_record(cls, record: Any) -> "FinancialFactRecord":
        row = _as_mapping(record)
        # A staging JSONL row may wrap the accepted normalized record.
        if row.get("disposition") == "accepted" and isinstance(row.get("record"), Mapping):
            row = row["record"]

        provenance = row.get("provenance") if isinstance(row.get("provenance"), Mapping) else {}
        value = row.get("metric_value", row.get("reported_value"))
        if value is None:
            raise AnalyticsInputError("metric_value is required")

        company_id = str(row.get("company_id") or "").strip()
        company_name = str(row.get("company_name") or "").strip()
        metric_name = str(row.get("metric_name") or "").strip().lower()
        unit = str(row.get("unit") or "").strip()
        source_id = str(row.get("source_id") or provenance.get("source_id") or "").strip()
        source_version = str(row.get("source_version") or "1").strip()
        currency_raw = row.get("currency")
        currency = str(currency_raw).strip().upper() if currency_raw not in (None, "") else None
        period_type = str(row.get("period_type") or "").strip().lower()
        period_kind = str(row.get("period_kind") or ("instant" if period_type == "instant" else "duration")).strip().lower()
        statement_type = str(row.get("statement_type") or "other").strip().lower()
        period_start = _parse_date(row.get("period_start"), "period_start")
        period_end = _parse_date(row.get("period_end"), "period_end", required=True)
        scale = _parse_optional_int(row.get("scale", 0), "scale")
        fiscal_year = _parse_optional_int(row.get("fiscal_year"), "fiscal_year")
        fiscal_period_raw = row.get("fiscal_period")
        fiscal_period = str(fiscal_period_raw).strip().upper() if fiscal_period_raw not in (None, "") else None

        if not company_id or not company_name or not metric_name or not unit or not source_id:
            raise AnalyticsInputError("company_id, company_name, metric_name, unit and source_id are required")
        if period_type not in _ALLOWED_PERIOD_TYPES:
            raise AnalyticsInputError(f"unsupported period_type: {period_type}")
        if period_kind not in _ALLOWED_PERIOD_KINDS:
            raise AnalyticsInputError(f"unsupported period_kind: {period_kind}")
        if (period_kind == "instant") != (period_type == "instant"):
            raise AnalyticsInputError("period_kind and period_type are inconsistent")
        if statement_type not in _ALLOWED_STATEMENTS:
            raise AnalyticsInputError(f"unsupported statement_type: {statement_type}")
        if period_kind == "instant" and period_start is not None:
            raise AnalyticsInputError("instant facts cannot have period_start")
        if period_kind == "duration" and period_start is None:
            raise AnalyticsInputError("duration facts require period_start")
        if period_start and period_start > period_end:
            raise AnalyticsInputError("period_start cannot be after period_end")
        if scale is None or not -18 <= scale <= 18:
            raise AnalyticsInputError("scale must be between -18 and 18")
        if currency is not None and (len(currency) != 3 or not currency.isalpha()):
            raise AnalyticsInputError("currency must be a three-letter code or None")
        if fiscal_year is not None and not 1900 <= fiscal_year <= 2200:
            raise AnalyticsInputError("fiscal_year is outside the supported range")
        if len(source_version) > 80:
            raise AnalyticsInputError("source_version exceeds 80 characters")
        if fiscal_period is not None and len(fiscal_period) > 8:
            raise AnalyticsInputError("fiscal_period exceeds 8 characters")

        synthetic_value = row.get("is_synthetic", provenance.get("is_synthetic", False))
        if isinstance(synthetic_value, str):
            is_synthetic = synthetic_value.strip().lower() in {"true", "1", "yes"}
        else:
            is_synthetic = bool(synthetic_value)

        return cls(
            company_id=company_id,
            company_name=company_name,
            metric_name=metric_name,
            reported_value=_parse_decimal(value, "metric_value"),
            currency=currency,
            unit=unit,
            period_kind=period_kind,
            period_type=period_type,
            period_start=period_start,
            period_end=period_end,
            fiscal_year=fiscal_year,
            fiscal_period=fiscal_period,
            scale=scale,
            statement_type=statement_type,
            source_id=source_id,
            source_version=source_version,
            external_record_id=(str(row.get("external_record_id") or provenance.get("external_record_id") or "") or None),
            original_concept=(str(row.get("original_concept") or "") or None),
            original_label=(str(row.get("original_label") or provenance.get("original_label") or "") or None),
            source_uri=(str(row.get("source_url") or row.get("source_uri") or provenance.get("source_uri") or "") or None),
            mapping_version=str(row.get("mapping_version") or provenance.get("mapping_version") or "1"),
            is_synthetic=is_synthetic,
        )

    @property
    def base_value(self) -> Decimal:
        """Return the value in base scale, preserving the original amount separately."""
        with localcontext() as ctx:
            ctx.prec = 50
            ctx.rounding = ROUND_HALF_EVEN
            return self.reported_value * (Decimal(10) ** self.scale)

    @property
    def reference(self) -> str:
        return self.external_record_id or f"{self.source_id}:{self.metric_name}:{self.period_end.isoformat()}"

    def to_dict(self) -> dict[str, Any]:
        return {
            "company_id": self.company_id,
            "company_name": self.company_name,
            "metric_name": self.metric_name,
            "reported_value": str(self.reported_value),
            "base_value": str(self.base_value),
            "currency": self.currency,
            "unit": self.unit,
            "period_kind": self.period_kind,
            "period_type": self.period_type,
            "period_start": self.period_start.isoformat() if self.period_start else None,
            "period_end": self.period_end.isoformat(),
            "fiscal_year": self.fiscal_year,
            "fiscal_period": self.fiscal_period,
            "scale": self.scale,
            "statement_type": self.statement_type,
            "source_id": self.source_id,
            "source_version": self.source_version,
            "external_record_id": self.external_record_id,
            "original_concept": self.original_concept,
            "original_label": self.original_label,
            "source_uri": self.source_uri,
            "mapping_version": self.mapping_version,
            "is_synthetic": self.is_synthetic,
        }


@dataclass(frozen=True, slots=True)
class MetricResult:
    name: str
    category: str
    value: Decimal | None
    unit: str
    formula: str
    status: str
    reason: str | None = None
    input_metrics: tuple[str, ...] = ()
    source_references: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "category": self.category,
            "value": str(self.value) if self.value is not None else None,
            "unit": self.unit,
            "formula": self.formula,
            "status": self.status,
            "reason": self.reason,
            "input_metrics": list(self.input_metrics),
            "source_references": list(self.source_references),
            "warnings": list(self.warnings),
        }


@dataclass(frozen=True, slots=True)
class PeriodAnalysis:
    company_id: str
    company_name: str
    source_id: str
    source_version: str
    currency: str | None
    unit: str
    is_synthetic: bool
    period_kind: str
    period_type: str
    period_start: date | None
    period_end: date
    fiscal_year: int | None
    fiscal_period: str | None
    statements: dict[str, dict[str, str]]
    metrics: dict[str, MetricResult]
    warnings: tuple[str, ...] = ()
    fact_details: dict[str, dict[str, dict[str, Any]]] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "company_id": self.company_id,
            "company_name": self.company_name,
            "source_id": self.source_id,
            "source_version": self.source_version,
            "currency": self.currency,
            "unit": self.unit,
            "is_synthetic": self.is_synthetic,
            "period": {
                "period_kind": self.period_kind,
                "period_type": self.period_type,
                "period_start": self.period_start.isoformat() if self.period_start else None,
                "period_end": self.period_end.isoformat(),
                "fiscal_year": self.fiscal_year,
                "fiscal_period": self.fiscal_period,
            },
            "statements": self.statements,
            "fact_details": self.fact_details,
            "metrics": {name: result.to_dict() for name, result in sorted(self.metrics.items())},
            "warnings": list(self.warnings),
        }


@dataclass(frozen=True, slots=True)
class AnalyticsReport:
    schema_version: int
    engine_version: str
    company_id: str
    company_name: str
    period_count: int
    periods: tuple[PeriodAnalysis, ...]
    input_fact_count: int
    excluded_fact_count: int
    warnings: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "engine_version": self.engine_version,
            "company_id": self.company_id,
            "company_name": self.company_name,
            "period_count": self.period_count,
            "input_fact_count": self.input_fact_count,
            "excluded_fact_count": self.excluded_fact_count,
            "warnings": list(self.warnings),
            "periods": [period.to_dict() for period in self.periods],
        }
