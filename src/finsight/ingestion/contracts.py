from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any, Protocol, runtime_checkable


@dataclass(frozen=True)
class Provenance:
    source_id: str
    collected_at: datetime
    external_record_id: str | None = None
    source_uri: str | None = None
    published_at: datetime | None = None
    updated_at: datetime | None = None
    original_label: str | None = None
    extraction_method: str = "manual"
    confidence: Decimal | None = None
    mapping_version: str = "1"
    reported_timezone: str | None = None
    is_synthetic: bool = False

    def __post_init__(self) -> None:
        if not self.source_id.strip():
            raise ValueError("source_id is required")
        if self.collected_at.tzinfo is None:
            raise ValueError("collected_at must be timezone-aware")
        for name in ("published_at", "updated_at"):
            value = getattr(self, name)
            if value is not None and value.tzinfo is None:
                raise ValueError(f"{name} must be timezone-aware when supplied")
        if self.confidence is not None and (
            not self.confidence.is_finite() or not (Decimal("0") <= self.confidence <= Decimal("1"))
        ):
            raise ValueError("confidence must be finite and between 0 and 1")
        limits = {
            "external_record_id": 200, "original_label": 300,
            "extraction_method": 80, "mapping_version": 80,
            "reported_timezone": 64,
        }
        for field_name, maximum in limits.items():
            value = getattr(self, field_name)
            if value is not None and len(value) > maximum:
                raise ValueError(f"{field_name} exceeds {maximum} characters")
        if self.source_uri is not None and len(self.source_uri) > 4000:
            raise ValueError("source_uri exceeds 4000 characters")

    @classmethod
    def now(cls, source_id: str, **kwargs: Any) -> "Provenance":
        return cls(source_id=source_id, collected_at=datetime.now(timezone.utc), **kwargs)

    def to_dict(self) -> dict[str, Any]:
        value = asdict(self)
        for key in ("collected_at", "published_at", "updated_at"):
            if value[key] is not None:
                value[key] = value[key].isoformat()
        if value["confidence"] is not None:
            value["confidence"] = str(value["confidence"])
        return value


@dataclass(frozen=True)
class FinancialFact:
    company_id: str
    company_name: str
    metric_name: str
    metric_value: Decimal
    currency: str | None
    unit: str
    period_kind: str
    period_type: str
    period_end: date
    provenance: Provenance
    period_start: date | None = None
    fiscal_year: int | None = None
    fiscal_period: str | None = None
    scale: int = 0
    statement_type: str = "other"
    original_concept: str | None = None
    source_version: str = "1"
    is_delayed: bool | None = None
    adjustment_type: str | None = None

    def __post_init__(self) -> None:
        if not self.company_id.strip() or len(self.company_id) > 100 or not self.company_name.strip() or len(self.company_name) > 300:
            raise ValueError("company_id/company_name are required and must fit database limits")
        if not self.metric_name.strip() or len(self.metric_name) > 160 or not self.unit.strip() or len(self.unit) > 60:
            raise ValueError("metric_name and unit are required and must fit database limits")
        if not self.metric_value.is_finite():
            raise ValueError("metric_value must be finite")
        if abs(self.metric_value) >= Decimal("1e20"):
            raise ValueError("metric_value exceeds NUMERIC(28,8) integer range")
        if self.metric_value.as_tuple().exponent < -8:
            raise ValueError("metric_value supports at most 8 decimal places")
        if self.period_kind not in {"instant", "duration"}:
            raise ValueError("period_kind must be instant or duration")
        if self.period_type not in {"instant", "annual", "quarterly", "monthly", "other"}:
            raise ValueError("unsupported period_type")
        if self.period_kind == "instant" and self.period_start is not None:
            raise ValueError("instant facts cannot have period_start")
        if self.period_start and self.period_start > self.period_end:
            raise ValueError("period_start cannot be after period_end")
        if self.currency is not None and (len(self.currency) != 3 or not self.currency.isalpha() or not self.currency.isupper()):
            raise ValueError("currency must be a three-letter uppercase code or None")
        if self.fiscal_period is not None and len(self.fiscal_period) > 8:
            raise ValueError("fiscal_period exceeds 8 characters")
        if self.statement_type not in {"income_statement", "balance_sheet", "cash_flow", "other"}:
            raise ValueError("unsupported statement_type")
        if self.original_concept is not None and len(self.original_concept) > 160:
            raise ValueError("original_concept exceeds 160 characters")
        if len(self.source_version) > 80:
            raise ValueError("source_version exceeds 80 characters")
        if not -18 <= self.scale <= 18:
            raise ValueError("scale must be between -18 and 18")
        if self.fiscal_year is not None and not 1900 <= self.fiscal_year <= 2200:
            raise ValueError("fiscal_year is outside the supported range")

    def to_dict(self) -> dict[str, Any]:
        return {
            "company_id": self.company_id,
            "company_name": self.company_name,
            "metric_name": self.metric_name,
            "metric_value": str(self.metric_value),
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
            "original_concept": self.original_concept,
            "source_version": self.source_version,
            "is_delayed": self.is_delayed,
            "adjustment_type": self.adjustment_type,
            "provenance": self.provenance.to_dict(),
        }


@runtime_checkable
class FinancialDataConnector(Protocol):
    """Provider-neutral connector contract; implementations must preserve provenance."""

    source_id: str
    provider_name: str

    def fetch(self, identifier: str) -> Any: ...

    def parse(self, payload: Any) -> list[dict[str, Any]]: ...

    def normalize(self, records: list[dict[str, Any]]) -> list[FinancialFact]: ...

    def validate(self, records: list[FinancialFact]) -> list[dict[str, str]]: ...

    def provenance(self, record: dict[str, Any]) -> Provenance: ...
