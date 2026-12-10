from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
from typing import Any, Iterable

from .contracts import FinancialFact
from .canonical import apply_reported_scale


@dataclass(frozen=True)
class QualityIssue:
    severity: str
    code: str
    message: str
    external_record_id: str | None = None

    def to_dict(self) -> dict[str, str | None]:
        return {"severity": self.severity, "issue_code": self.code,
                "message": self.message, "external_record_id": self.external_record_id}


def reconcile_counts(rows_seen: int, rows_accepted: int, rows_rejected: int) -> None:
    values = (rows_seen, rows_accepted, rows_rejected)
    if any(not isinstance(value, int) or value < 0 for value in values):
        raise ValueError("Ingestion counts must be non-negative integers")
    if rows_accepted + rows_rejected != rows_seen:
        raise ValueError("Accepted + rejected row counts must equal rows_seen")


def load_quality_policy(project_root: Path) -> dict[str, Any]:
    path = Path(project_root) / "config" / "financial_data" / "quality_policy.json"
    try:
        policy = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot load quality policy: {exc}") from exc
    if not isinstance(policy, dict) or policy.get("schema_version") != 1:
        raise ValueError("Unsupported quality-policy schema")
    try:
        outlier = policy["outlier_review"]
        minimum = int(outlier["minimum_observations"])
        threshold = Decimal(str(outlier["modified_z_score_threshold"]))
        gaps = policy["period_coverage"]["maximum_gap_days"]
        normalized_gaps = {key: int(value) for key, value in gaps.items()}
        tolerance = Decimal(str(policy["balance_sheet"]["default_tolerance_in_reported_base_units"]))
    except (KeyError, TypeError, ValueError, InvalidOperation) as exc:
        raise ValueError("Quality policy contains invalid threshold values") from exc
    if minimum < 3 or not threshold.is_finite() or threshold <= 0:
        raise ValueError("Outlier policy values must be positive and minimum observations at least 3")
    if any(value <= 0 for value in normalized_gaps.values()) or not tolerance.is_finite() or tolerance < 0:
        raise ValueError("Period gap limits must be positive and balance tolerance non-negative")
    if (
        outlier.get("automatic_removal") is not False
        or policy["period_coverage"].get("forward_fill") is not False
        or policy["period_coverage"].get("interpolation") is not False
        or policy.get("balance_sheet", {}).get("automatic_adjustment") is not False
    ):
        raise ValueError("Quality policy must not enable automatic removal, adjustment, forward-fill or interpolation")
    return policy


def validate_fact_set(
    facts: Iterable[FinancialFact], *, policy: dict[str, Any] | None = None
) -> list[QualityIssue]:
    """Cross-record checks. Warnings never mutate or silently remove source facts."""
    items = list(facts)
    issues: list[QualityIssue] = []
    outlier_policy = (policy or {}).get("outlier_review", {})
    minimum_observations = int(outlier_policy.get("minimum_observations", 5))
    outlier_threshold = Decimal(str(outlier_policy.get("modified_z_score_threshold", "6.0")))
    unit_by_company_metric: dict[tuple[str, str], set[tuple[str | None, str]]] = defaultdict(set)
    seen_periods: set[tuple[str, str, str, str, str]] = set()

    for fact in items:
        unit_by_company_metric[(fact.company_id, fact.metric_name)].add((fact.currency, fact.unit))
        key = (fact.company_id, fact.metric_name, fact.period_kind,
               fact.period_start.isoformat() if fact.period_start else "", fact.period_end.isoformat())
        if key in seen_periods:
            issues.append(QualityIssue("warning", "overlapping_or_duplicate_period",
                                       "More than one fact uses the same company/metric/period key; review source version and context.",
                                       fact.provenance.external_record_id))
        seen_periods.add(key)

    for (company_id, metric_name), units in unit_by_company_metric.items():
        if len(units) > 1:
            issues.append(QualityIssue("warning", "unit_currency_inconsistency",
                                       f"{company_id}/{metric_name} appears with multiple currency/unit pairs: {sorted(map(str, units))}."))

    # Outliers use Decimal-only robust median/MAD and remain warnings only.
    # No conversion to binary float is allowed in a financial validation path.
    def decimal_median(values: list[Decimal]) -> Decimal:
        ordered = sorted(values)
        middle = len(ordered) // 2
        if len(ordered) % 2:
            return ordered[middle]
        return (ordered[middle - 1] + ordered[middle]) / Decimal(2)

    grouped: dict[tuple[str, str, str], list[FinancialFact]] = defaultdict(list)
    for fact in items:
        grouped[(fact.company_id, fact.metric_name, fact.unit)].append(fact)
    for _, rows in grouped.items():
        if len(rows) < minimum_observations:
            continue
        values = [row.metric_value for row in rows]
        center = decimal_median(values)
        deviations = [abs(value - center) for value in values]
        mad = decimal_median(deviations)
        if mad == 0:
            continue
        for row, value in zip(rows, values):
            modified_z = Decimal("0.6745") * (value - center) / mad
            if abs(modified_z) > outlier_threshold:
                issues.append(QualityIssue(
                    "warning", "statistical_outlier_review",
                    f"Value is a statistical outlier (modified z-score {modified_z.quantize(Decimal('0.01'))}); retained for human review.",
                    row.provenance.external_record_id,
                ))
    return issues


def check_balance_sheet_equation(
    assets: Decimal, liabilities: Decimal, equity: Decimal, tolerance: Decimal = Decimal("0")
) -> QualityIssue | None:
    if any(not value.is_finite() for value in (assets, liabilities, equity, tolerance)) or tolerance < 0:
        raise ValueError("Balance-sheet values and tolerance must be finite; tolerance must be non-negative")
    difference = abs(assets - (liabilities + equity))
    if difference > tolerance:
        return QualityIssue("warning", "balance_sheet_out_of_balance",
                            f"Assets differ from liabilities plus equity by {difference}; configured tolerance is {tolerance}.")
    return None


def validate_period_sequence(
    facts: Iterable[FinancialFact], *, policy: dict[str, Any] | None = None
) -> list[QualityIssue]:
    issues: list[QualityIssue] = []
    gap_limits = (policy or {}).get("period_coverage", {}).get(
        "maximum_gap_days", {"annual": 400, "quarterly": 130, "monthly": 45}
    )
    grouped: dict[tuple[str, str], list[FinancialFact]] = defaultdict(list)
    for fact in facts:
        if fact.period_kind == "duration":
            grouped[(fact.company_id, fact.metric_name)].append(fact)
    for (company_id, metric), rows in grouped.items():
        # Check overlaps across all duration types (annual/quarterly overlap is itself useful evidence).
        ordered_all = sorted(rows, key=lambda x: (x.period_start or x.period_end, x.period_end))
        for previous, current in zip(ordered_all, ordered_all[1:]):
            if previous.period_start and current.period_start and current.period_start <= previous.period_end:
                issues.append(QualityIssue("warning", "period_overlap",
                                           f"Overlapping duration periods for {company_id}/{metric}; verify annual, YTD and discrete-quarter contexts.",
                                           current.provenance.external_record_id))

        # Gaps are evaluated only among like period classes, never by mixing FY and Q observations.
        by_period_type: dict[str, list[FinancialFact]] = defaultdict(list)
        for row in rows:
            by_period_type[row.period_type].append(row)
        for period_type, same_type_rows in by_period_type.items():
            ordered = sorted(same_type_rows, key=lambda x: (x.period_start or x.period_end, x.period_end))
            for previous, current in zip(ordered, ordered[1:]):
                gap_days = (current.period_end - previous.period_end).days
                if period_type in gap_limits and gap_days > int(gap_limits[period_type]):
                    issues.append(QualityIssue(
                        "warning", "missing_period_coverage",
                        f"A {period_type} coverage gap of {gap_days} days exists for {company_id}/{metric}; no value was inferred or forward-filled.",
                        current.provenance.external_record_id,
                    ))
    return issues


def check_balance_sheet_facts(
    facts: Iterable[FinancialFact], tolerance: Decimal | None = None,
    *, policy: dict[str, Any] | None = None,
) -> QualityIssue | None:
    """Check assets = liabilities + equity only when period, unit and currency are comparable."""
    if tolerance is None:
        configured = (policy or {}).get("balance_sheet", {}).get(
            "default_tolerance_in_reported_base_units", "0"
        )
        tolerance = Decimal(str(configured))
    by_metric = {fact.metric_name: fact for fact in facts}
    required = ("assets", "liabilities", "stockholders_equity")
    if not all(name in by_metric for name in required):
        return None
    selected = [by_metric[name] for name in required]
    anchor = selected[0]
    comparable = all(
        fact.company_id == anchor.company_id
        and fact.period_kind == anchor.period_kind
        and fact.period_start == anchor.period_start
        and fact.period_end == anchor.period_end
        and fact.currency == anchor.currency
        and fact.unit == anchor.unit
        for fact in selected[1:]
    )
    if not comparable:
        return QualityIssue(
            "warning", "balance_sheet_inputs_not_comparable",
            "Assets, liabilities and equity do not share the same company, period, currency and unit; arithmetic validation was skipped.",
        )
    values = [apply_reported_scale(fact.metric_value, fact.scale) for fact in selected]
    return check_balance_sheet_equation(values[0], values[1], values[2], tolerance)


def validate_balance_sheet_sets(
    facts: Iterable[FinancialFact], *, policy: dict[str, Any] | None = None
) -> list[QualityIssue]:
    grouped: dict[tuple[str, str, str, str], list[FinancialFact]] = defaultdict(list)
    for fact in facts:
        period_start = fact.period_start.isoformat() if fact.period_start else ""
        grouped[(fact.company_id, fact.period_kind, period_start, fact.period_end.isoformat())].append(fact)
    issues: list[QualityIssue] = []
    for group in grouped.values():
        issue = check_balance_sheet_facts(group, policy=policy)
        if issue is not None:
            issues.append(issue)
    return issues
