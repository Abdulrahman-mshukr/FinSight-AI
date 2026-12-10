from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from .models import FinancialFactRecord


@dataclass(frozen=True, slots=True)
class PeriodIdentity:
    company_id: str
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

    @classmethod
    def from_fact(cls, fact: FinancialFactRecord) -> "PeriodIdentity":
        return cls(
            company_id=fact.company_id,
            source_id=fact.source_id,
            source_version=fact.source_version,
            currency=fact.currency,
            unit=fact.unit,
            is_synthetic=fact.is_synthetic,
            period_kind=fact.period_kind,
            period_type=fact.period_type,
            period_start=fact.period_start,
            period_end=fact.period_end,
            fiscal_year=fact.fiscal_year,
            fiscal_period=fact.fiscal_period,
        )


@dataclass(frozen=True, slots=True)
class BalanceIdentity:
    company_id: str
    source_id: str
    source_version: str
    currency: str | None
    unit: str
    is_synthetic: bool
    period_end: date

    @classmethod
    def from_fact(cls, fact: FinancialFactRecord) -> "BalanceIdentity":
        return cls(
            company_id=fact.company_id,
            source_id=fact.source_id,
            source_version=fact.source_version,
            currency=fact.currency,
            unit=fact.unit,
            is_synthetic=fact.is_synthetic,
            period_end=fact.period_end,
        )


def duration_days(fact: FinancialFactRecord) -> int | None:
    if fact.period_kind != "duration" or fact.period_start is None:
        return None
    return (fact.period_end - fact.period_start).days + 1


def same_year_comparison_candidate(
    current: PeriodIdentity,
    candidate: PeriodIdentity,
    *,
    annual_days_tolerance: int = 7,
    quarterly_days_tolerance: int = 5,
) -> bool:
    """Match FY-to-FY or same fiscal quarter YoY; never compare adjacent quarters or YTD to a quarter."""
    if current.period_kind != "duration" or candidate.period_kind != "duration":
        return False
    if current.period_type not in {"annual", "quarterly"} or candidate.period_type != current.period_type:
        return False
    if current.fiscal_year is None or candidate.fiscal_year != current.fiscal_year - 1:
        return False
    if not current.fiscal_period or candidate.fiscal_period != current.fiscal_period:
        return False
    shared = (
        current.company_id == candidate.company_id
        and current.source_id == candidate.source_id
        and current.source_version == candidate.source_version
        and current.currency == candidate.currency
        and current.unit == candidate.unit
        and current.is_synthetic == candidate.is_synthetic
    )
    if not shared:
        return False
    current_days = (current.period_end - current.period_start).days + 1 if current.period_start else 0
    candidate_days = (candidate.period_end - candidate.period_start).days + 1 if candidate.period_start else 0
    if current_days <= 0 or candidate_days <= 0:
        return False
    tolerance = annual_days_tolerance if current.period_type == "annual" else quarterly_days_tolerance
    return abs(current_days - candidate_days) <= tolerance
