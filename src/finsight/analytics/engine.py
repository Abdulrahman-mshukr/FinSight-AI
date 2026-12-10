from __future__ import annotations
from decimal import ROUND_HALF_EVEN

from collections import defaultdict
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal, DivisionByZero, InvalidOperation, localcontext
from typing import Any, Iterable, Mapping

from .models import (
    AnalyticsInputError,
    AnalyticsReport,
    FinancialFactRecord,
    MetricResult,
    PeriodAnalysis,
)
from .periods import BalanceIdentity, PeriodIdentity, same_year_comparison_candidate

ENGINE_VERSION = "financial-analytics-v1.0.0"
_ZERO = Decimal("0")
_ONE_HUNDRED = Decimal("100")


@dataclass
class _StatementBucket:
    identity: PeriodIdentity
    company_name: str
    values: dict[str, FinancialFactRecord]


def _as_decimal(value: Decimal | int | str) -> Decimal:
    return value if isinstance(value, Decimal) else Decimal(str(value))


def _safe_divide(numerator: Decimal | None, denominator: Decimal | None) -> tuple[Decimal | None, str | None]:
    if numerator is None:
        return None, "required numerator is missing"
    if denominator is None:
        return None, "required denominator is missing"
    if denominator == 0:
        return None, "denominator is zero"
    try:
        with localcontext() as ctx:
            ctx.prec = 34
            ctx.rounding = ROUND_HALF_EVEN
            return numerator / denominator, None
    except (DivisionByZero, InvalidOperation):
        return None, "division is not defined for these inputs"


def _period_label(identity: PeriodIdentity) -> str:
    return f"{identity.period_type}:{identity.fiscal_year or 'unknown'}:{identity.fiscal_period or 'unlabelled'}:{identity.period_end.isoformat()}"


class FinancialAnalyticsEngine:
    """Deterministic financial statement and ratio engine using Decimal only.

    Input records follow the Part 03 FinancialFact/processed-JSONL contract. Amounts
    are scaled into base units exactly once. Currency, unit, source version and
    synthetic status are hard grouping boundaries; facts are never mixed across them.
    """

    def __init__(
        self,
        *,
        balance_sheet_tolerance: Decimal | str = Decimal("0"),
        annual_days_tolerance: int = 7,
        quarterly_days_tolerance: int = 5,
    ) -> None:
        self.balance_sheet_tolerance = _as_decimal(balance_sheet_tolerance)
        if not self.balance_sheet_tolerance.is_finite() or self.balance_sheet_tolerance < 0:
            raise ValueError("balance_sheet_tolerance must be a finite non-negative Decimal")
        if annual_days_tolerance < 0 or quarterly_days_tolerance < 0:
            raise ValueError("period day tolerances cannot be negative")
        self.annual_days_tolerance = annual_days_tolerance
        self.quarterly_days_tolerance = quarterly_days_tolerance

    def analyze(self, records: Iterable[Any]) -> tuple[AnalyticsReport, ...]:
        # Keep all intermediate Decimal arithmetic deterministic and independent
        # of a caller's ambient decimal context.
        with localcontext() as ctx:
            ctx.prec = 50
            ctx.rounding = ROUND_HALF_EVEN
            return self._analyze(records)

    def _analyze(self, records: Iterable[Any]) -> tuple[AnalyticsReport, ...]:
        facts = [FinancialFactRecord.from_record(item) for item in records]
        if not facts:
            raise AnalyticsInputError("at least one accepted financial fact is required")

        # Count each accepted input fact once per report group, independently of
        # how an instant balance-sheet snapshot is reused by multiple flow periods.
        group_fact_counts: dict[tuple[str, str, str, str | None, str, bool], int] = defaultdict(int)
        group_excluded_counts: dict[tuple[str, str, str, str | None, str, bool], int] = defaultdict(int)
        group_names: dict[tuple[str, str, str, str | None, str, bool], str] = {}
        for fact in facts:
            group_key = (fact.company_id, fact.source_id, fact.source_version, fact.currency, fact.unit, fact.is_synthetic)
            if group_key in group_names and group_names[group_key] != fact.company_name:
                raise AnalyticsInputError(f"conflicting company_name values in one analytics scope for {fact.company_id}")
            group_names[group_key] = fact.company_name
            if fact.statement_type == "other":
                group_excluded_counts[group_key] += 1
            else:
                group_fact_counts[group_key] += 1

        # Keep each issuer/source/version/currency/unit/synthetic collection separate.
        duration_buckets: dict[PeriodIdentity, _StatementBucket] = {}
        balance_buckets: dict[BalanceIdentity, _StatementBucket] = {}

        for fact in facts:
            if fact.statement_type == "other":
                continue
            if fact.statement_type == "balance_sheet":
                if fact.period_kind != "instant":
                    raise AnalyticsInputError(
                        f"balance-sheet fact {fact.metric_name} must be an instant observation"
                    )
                identity = BalanceIdentity.from_fact(fact)
                bucket = balance_buckets.setdefault(
                    identity,
                    _StatementBucket(
                        identity=PeriodIdentity(
                            company_id=fact.company_id,
                            source_id=fact.source_id,
                            source_version=fact.source_version,
                            currency=fact.currency,
                            unit=fact.unit,
                            is_synthetic=fact.is_synthetic,
                            period_kind="instant",
                            period_type="instant",
                            period_start=None,
                            period_end=fact.period_end,
                            fiscal_year=fact.fiscal_year,
                            fiscal_period=fact.fiscal_period,
                        ),
                        company_name=fact.company_name,
                        values={},
                    ),
                )
            else:
                if fact.period_kind != "duration":
                    raise AnalyticsInputError(
                        f"{fact.statement_type} fact {fact.metric_name} must be a duration observation"
                    )
                identity = PeriodIdentity.from_fact(fact)
                bucket = duration_buckets.setdefault(
                    identity, _StatementBucket(identity, fact.company_name, {})
                )
            if fact.metric_name in bucket.values:
                previous = bucket.values[fact.metric_name]
                raise AnalyticsInputError(
                    "ambiguous duplicate metric in the same statement scope: "
                    f"{fact.metric_name} for {_period_label(bucket.identity)} "
                    f"({previous.reference}; {fact.reference})"
                )
            bucket.values[fact.metric_name] = fact

        # Balance snapshots are indexed only by exact issuer/source/version/currency/unit/as-of date.
        balance_index = balance_buckets
        period_rows: list[PeriodAnalysis] = []
        matched_balance_keys: set[BalanceIdentity] = set()

        for identity, duration_bucket in sorted(
            duration_buckets.items(),
            key=lambda item: (
                item[0].company_id,
                item[0].currency or "",
                item[0].unit,
                item[0].period_end,
                item[0].period_type,
                item[0].period_start or item[0].period_end,
                item[0].source_id,
                item[0].source_version,
            ),
        ):
            balance_key = BalanceIdentity(
                company_id=identity.company_id,
                source_id=identity.source_id,
                source_version=identity.source_version,
                currency=identity.currency,
                unit=identity.unit,
                is_synthetic=identity.is_synthetic,
                period_end=identity.period_end,
            )
            balance_bucket = balance_index.get(balance_key)
            if balance_bucket:
                matched_balance_keys.add(balance_key)
            statement_maps: dict[str, dict[str, FinancialFactRecord]] = {
                "income_statement": {},
                "balance_sheet": balance_bucket.values if balance_bucket else {},
                "cash_flow": {},
            }
            for metric, fact in duration_bucket.values.items():
                statement_maps[fact.statement_type][metric] = fact

            period_rows.append(
                self._build_period(
                    identity,
                    duration_bucket.company_name,
                    statement_maps,
                    balance_index,
                )
            )

        # Include instant balance-sheet-only snapshots not already represented by a flow period.
        for balance_key, bucket in sorted(
            balance_index.items(),
            key=lambda item: (
                item[0].company_id,
                item[0].currency or "",
                item[0].unit,
                item[0].period_end,
                item[0].source_id,
            ),
        ):
            if balance_key in matched_balance_keys:
                continue
            statement_maps = {
                "income_statement": {},
                "balance_sheet": bucket.values,
                "cash_flow": {},
            }
            period_rows.append(
                self._build_period(
                    bucket.identity,
                    bucket.company_name,
                    statement_maps,
                    balance_index,
                )
            )

        if not period_rows:
            raise AnalyticsInputError(
                "no supported income_statement, balance_sheet or cash_flow facts were available for analysis"
            )

        # Year-over-year comparisons are attached to the current period, never sequential quarter growth.
        identities_by_row = [self._identity_from_period(row) for row in period_rows]
        updated_rows: list[PeriodAnalysis] = []
        for index, current in enumerate(period_rows):
            current_identity = identities_by_row[index]
            metrics = dict(current.metrics)
            if current.period_kind == "duration" and current.period_type in {"annual", "quarterly"}:
                candidates = [
                    (candidate_index, candidate)
                    for candidate_index, candidate in enumerate(period_rows)
                    if candidate_index != index
                    and same_year_comparison_candidate(
                        current_identity,
                        identities_by_row[candidate_index],
                        annual_days_tolerance=self.annual_days_tolerance,
                        quarterly_days_tolerance=self.quarterly_days_tolerance,
                    )
                ]
                previous = candidates[0][1] if len(candidates) == 1 else None
                for metric_name, source_metric in (
                    ("revenue_growth_yoy", "revenue"),
                    ("gross_profit_growth_yoy", "gross_profit"),
                    ("operating_income_growth_yoy", "operating_income"),
                    ("net_income_growth_yoy", "net_income"),
                    ("assets_growth_yoy", "assets"),
                    ("operating_cash_flow_growth_yoy", "operating_cash_flow"),
                    ("free_cash_flow_growth_yoy", "free_cash_flow"),
                ):
                    metrics[metric_name] = self._growth_metric(
                        current,
                        previous,
                        source_metric,
                        ambiguous=(len(candidates) > 1),
                        comparator_candidates=[candidate for _, candidate in candidates],
                    )
            updated_rows.append(
                PeriodAnalysis(
                    company_id=current.company_id,
                    company_name=current.company_name,
                    source_id=current.source_id,
                    source_version=current.source_version,
                    currency=current.currency,
                    unit=current.unit,
                    is_synthetic=current.is_synthetic,
                    period_kind=current.period_kind,
                    period_type=current.period_type,
                    period_start=current.period_start,
                    period_end=current.period_end,
                    fiscal_year=current.fiscal_year,
                    fiscal_period=current.fiscal_period,
                    statements=current.statements,
                    metrics=metrics,
                    warnings=current.warnings,
                    fact_details=current.fact_details,
                )
            )

        # A report is isolated by company, source, version, currency, unit and synthetic marker.
        report_groups: dict[tuple[str, str, str, str | None, str, bool], list[PeriodAnalysis]] = defaultdict(list)
        names: dict[tuple[str, str, str, str | None, str, bool], str] = {}
        for row in updated_rows:
            key = (
                row.company_id,
                row.source_id,
                row.source_version,
                row.currency,
                row.unit,
                row.is_synthetic,
            )
            report_groups[key].append(row)
            names[key] = row.company_name

        reports: list[AnalyticsReport] = []
        for key, rows in sorted(report_groups.items(), key=lambda item: (item[0][0], item[0][3] or "", item[0][4], item[0][1])):
            rows.sort(key=lambda row: (row.period_end, row.period_type, row.period_start or row.period_end))
            report_warnings: list[str] = []
            group_key = key
            excluded_count = group_excluded_counts.get(group_key, 0)
            if excluded_count:
                report_warnings.append(f"{excluded_count} fact(s) with statement_type='other' were excluded from statement calculations")
            reports.append(
                AnalyticsReport(
                    schema_version=1,
                    engine_version=ENGINE_VERSION,
                    company_id=key[0],
                    company_name=names[key],
                    period_count=len(rows),
                    periods=tuple(rows),
                    input_fact_count=group_fact_counts.get(group_key, 0),
                    excluded_fact_count=excluded_count,
                    warnings=tuple(report_warnings),
                )
            )
        return tuple(reports)

    @staticmethod
    def _identity_from_period(row: PeriodAnalysis) -> PeriodIdentity:
        return PeriodIdentity(
            company_id=row.company_id,
            source_id=row.source_id,
            source_version=row.source_version,
            currency=row.currency,
            unit=row.unit,
            is_synthetic=row.is_synthetic,
            period_kind=row.period_kind,
            period_type=row.period_type,
            period_start=row.period_start,
            period_end=row.period_end,
            fiscal_year=row.fiscal_year,
            fiscal_period=row.fiscal_period,
        )

    def _build_period(
        self,
        identity: PeriodIdentity,
        company_name: str,
        statement_maps: dict[str, dict[str, FinancialFactRecord]],
        balance_index: Mapping[BalanceIdentity, _StatementBucket],
    ) -> PeriodAnalysis:
        monetary_group = identity.currency is not None
        income = statement_maps["income_statement"]
        balance = statement_maps["balance_sheet"]
        cash = statement_maps["cash_flow"]
        values = {
            statement: {metric: fact.base_value for metric, fact in mapping.items()}
            for statement, mapping in statement_maps.items()
        }
        metrics: dict[str, MetricResult] = {}
        warnings: list[str] = []

        def get(statement: str, metric: str) -> Decimal | None:
            fact = statement_maps[statement].get(metric)
            return fact.base_value if fact else None

        def refs(*pairs: tuple[str, str]) -> tuple[str, ...]:
            return tuple(
                statement_maps[statement][metric].reference
                for statement, metric in pairs
                if metric in statement_maps[statement]
            )

        def put_ratio(
            name: str,
            category: str,
            numerator: Decimal | None,
            denominator: Decimal | None,
            formula: str,
            inputs: tuple[str, ...],
            references: tuple[str, ...],
            *,
            not_monetary_reason: str | None = None,
            warnings_for_metric: tuple[str, ...] = (),
        ) -> Decimal | None:
            if not monetary_group:
                result = MetricResult(name, category, None, "ratio", formula, "not_computable", "monetary currency is missing; non-monetary facts are not used for this ratio", inputs, references, warnings_for_metric)
            elif not_monetary_reason:
                result = MetricResult(name, category, None, "ratio", formula, "not_computable", not_monetary_reason, inputs, references, warnings_for_metric)
            else:
                value, reason = _safe_divide(numerator, denominator)
                result = MetricResult(name, category, value, "ratio", formula, "calculated" if reason is None else "not_computable", reason, inputs, references, warnings_for_metric)
            metrics[name] = result
            return result.value

        def put_amount(
            name: str,
            category: str,
            value: Decimal | None,
            formula: str,
            inputs: tuple[str, ...],
            references: tuple[str, ...],
            reason: str | None = None,
        ) -> Decimal | None:
            final_reason = reason or ("required source facts are missing" if value is None else None)
            metrics[name] = MetricResult(
                name,
                category,
                value,
                identity.unit,
                formula,
                "calculated" if value is not None and final_reason is None else "not_computable",
                final_reason,
                inputs,
                references,
            )
            return value

        # Income statement profitability.
        revenue = get("income_statement", "revenue")
        cogs = get("income_statement", "cost_of_revenue")
        gross_profit_reported = get("income_statement", "gross_profit")
        gross_profit = gross_profit_reported
        gross_profit_formula = "reported gross_profit"
        gross_profit_inputs = ("gross_profit",)
        gross_profit_refs = refs(("income_statement", "gross_profit"))
        gross_profit_reason = None
        if gross_profit is None and revenue is not None and cogs is not None and cogs >= 0:
            gross_profit = revenue - cogs
            gross_profit_formula = "revenue - cost_of_revenue (expense stored as non-negative magnitude)"
            gross_profit_inputs = ("revenue", "cost_of_revenue")
            gross_profit_refs = refs(("income_statement", "revenue"), ("income_statement", "cost_of_revenue"))
        elif gross_profit is None and cogs is not None and cogs < 0:
            gross_profit_reason = "cost_of_revenue is negative; sign convention is ambiguous"
        put_amount("gross_profit", "profitability", gross_profit, gross_profit_formula, gross_profit_inputs, gross_profit_refs, gross_profit_reason)
        if gross_profit_reported is not None and revenue is not None and cogs is not None and cogs >= 0:
            discrepancy = gross_profit_reported - (revenue - cogs)
            if discrepancy != 0:
                warnings.append(f"gross_profit_reconciliation_difference:{discrepancy}")

        put_ratio("gross_margin", "profitability", gross_profit, revenue, "gross_profit / revenue", ("gross_profit", "revenue"), gross_profit_refs + refs(("income_statement", "revenue")))
        put_ratio("operating_margin", "profitability", get("income_statement", "operating_income"), revenue, "operating_income / revenue", ("operating_income", "revenue"), refs(("income_statement", "operating_income"), ("income_statement", "revenue")))
        put_ratio("net_margin", "profitability", get("income_statement", "net_income"), revenue, "net_income / revenue", ("net_income", "revenue"), refs(("income_statement", "net_income"), ("income_statement", "revenue")))

        # Liquidity and leverage: same-period balance-sheet facts only.
        current_assets = get("balance_sheet", "current_assets")
        current_liabilities = get("balance_sheet", "current_liabilities")
        inventory = get("balance_sheet", "inventory")
        cash = get("balance_sheet", "cash_and_equivalents")
        assets = get("balance_sheet", "assets")
        liabilities = get("balance_sheet", "liabilities")
        equity = get("balance_sheet", "stockholders_equity")
        put_ratio("current_ratio", "liquidity", current_assets, current_liabilities, "current_assets / current_liabilities", ("current_assets", "current_liabilities"), refs(("balance_sheet", "current_assets"), ("balance_sheet", "current_liabilities")))
        quick_assets = current_assets - inventory if current_assets is not None and inventory is not None else None
        put_ratio("quick_ratio", "liquidity", quick_assets, current_liabilities, "(current_assets - inventory) / current_liabilities", ("current_assets", "inventory", "current_liabilities"), refs(("balance_sheet", "current_assets"), ("balance_sheet", "inventory"), ("balance_sheet", "current_liabilities")))
        put_ratio("cash_ratio", "liquidity", cash, current_liabilities, "cash_and_equivalents / current_liabilities", ("cash_and_equivalents", "current_liabilities"), refs(("balance_sheet", "cash_and_equivalents"), ("balance_sheet", "current_liabilities")))
        put_ratio("debt_ratio", "leverage", liabilities, assets, "liabilities / assets", ("liabilities", "assets"), refs(("balance_sheet", "liabilities"), ("balance_sheet", "assets")))
        put_ratio("debt_to_equity", "leverage", liabilities, equity, "liabilities / stockholders_equity", ("liabilities", "stockholders_equity"), refs(("balance_sheet", "liabilities"), ("balance_sheet", "stockholders_equity")))
        put_ratio("equity_ratio", "leverage", equity, assets, "stockholders_equity / assets", ("stockholders_equity", "assets"), refs(("balance_sheet", "stockholders_equity"), ("balance_sheet", "assets")))
        put_amount("working_capital", "liquidity", current_assets - current_liabilities if current_assets is not None and current_liabilities is not None else None, "current_assets - current_liabilities", ("current_assets", "current_liabilities"), refs(("balance_sheet", "current_assets"), ("balance_sheet", "current_liabilities")))

        # Average-balance efficiency and returns require an exact opening balance-sheet date.
        opening_balance: _StatementBucket | None = None
        if identity.period_kind == "duration" and identity.period_start is not None:
            opening_date = identity.period_start - timedelta(days=1)
            opening_key = BalanceIdentity(
                identity.company_id, identity.source_id, identity.source_version,
                identity.currency, identity.unit, identity.is_synthetic, opening_date,
            )
            opening_balance = balance_index.get(opening_key)
        opening_values = opening_balance.values if opening_balance else {}

        def average_balance(metric: str) -> Decimal | None:
            ending = get("balance_sheet", metric)
            opening_fact = opening_values.get(metric)
            if ending is None or opening_fact is None:
                return None
            return (ending + opening_fact.base_value) / Decimal("2")

        def avg_refs(metric: str) -> tuple[str, ...]:
            selected = []
            current_fact = balance.get(metric)
            opening_fact = opening_values.get(metric)
            if current_fact:
                selected.append(current_fact.reference)
            if opening_fact:
                selected.append(opening_fact.reference)
            return tuple(selected)

        avg_assets = average_balance("assets")
        avg_equity = average_balance("stockholders_equity")
        avg_inventory = average_balance("inventory")
        avg_receivables = average_balance("accounts_receivable")
        period_days = (identity.period_end - identity.period_start).days + 1 if identity.period_start else None
        if not monetary_group:
            efficiency_reason = "monetary currency is missing; non-monetary facts are not used for this ratio"
        elif opening_balance is None:
            efficiency_reason = "an exact opening balance sheet (the day before period_start) is required"
        else:
            efficiency_reason = None
        put_ratio("return_on_assets", "profitability", get("income_statement", "net_income"), avg_assets, "net_income / average_assets", ("net_income", "opening_assets", "closing_assets"), refs(("income_statement", "net_income")) + avg_refs("assets"), not_monetary_reason=efficiency_reason)
        put_ratio("return_on_equity", "profitability", get("income_statement", "net_income"), avg_equity, "net_income / average_stockholders_equity", ("net_income", "opening_stockholders_equity", "closing_stockholders_equity"), refs(("income_statement", "net_income")) + avg_refs("stockholders_equity"), not_monetary_reason=efficiency_reason)
        put_ratio("asset_turnover", "efficiency", revenue, avg_assets, "revenue / average_assets", ("revenue", "opening_assets", "closing_assets"), refs(("income_statement", "revenue")) + avg_refs("assets"), not_monetary_reason=efficiency_reason)
        inventory_turnover_reason = efficiency_reason
        if cogs is not None and cogs < 0:
            inventory_turnover_reason = "cost_of_revenue is negative; sign convention is ambiguous"
        put_ratio("inventory_turnover", "efficiency", cogs, avg_inventory, "cost_of_revenue / average_inventory", ("cost_of_revenue", "opening_inventory", "closing_inventory"), refs(("income_statement", "cost_of_revenue")) + avg_refs("inventory"), not_monetary_reason=inventory_turnover_reason)
        put_ratio("receivables_turnover", "efficiency", revenue, avg_receivables, "revenue / average_accounts_receivable", ("revenue", "opening_accounts_receivable", "closing_accounts_receivable"), refs(("income_statement", "revenue")) + avg_refs("accounts_receivable"), not_monetary_reason=efficiency_reason)
        dio_value, dio_reason = _safe_divide(Decimal(period_days) if period_days else None, metrics["inventory_turnover"].value)
        metrics["days_inventory_outstanding"] = MetricResult(
            name="days_inventory_outstanding", category="efficiency", value=dio_value,
            unit="days", formula="days_in_period / inventory_turnover",
            status="calculated" if dio_reason is None else "not_computable",
            reason=dio_reason or ("period duration is unavailable" if period_days is None else None),
            input_metrics=("period_days", "inventory_turnover"),
            source_references=metrics["inventory_turnover"].source_references,
        )
        dso_value, dso_reason = _safe_divide(Decimal(period_days) if period_days else None, metrics["receivables_turnover"].value)
        metrics["days_sales_outstanding"] = MetricResult(
            name="days_sales_outstanding", category="efficiency", value=dso_value,
            unit="days", formula="days_in_period / receivables_turnover",
            status="calculated" if dso_reason is None else "not_computable",
            reason=dso_reason or ("period duration is unavailable" if period_days is None else None),
            input_metrics=("period_days", "receivables_turnover"),
            source_references=metrics["receivables_turnover"].source_references,
        )

        # Cash-flow analysis retains reported signs; capex is a cash-spend concept and is treated as magnitude.
        operating_cf = get("cash_flow", "operating_cash_flow")
        investing_cf = get("cash_flow", "investing_cash_flow")
        financing_cf = get("cash_flow", "financing_cash_flow")
        capex = get("cash_flow", "capital_expenditure")
        net_income = get("income_statement", "net_income")
        free_cash_flow = operating_cf - abs(capex) if operating_cf is not None and capex is not None else None
        put_amount("free_cash_flow", "cash_flow", free_cash_flow, "operating_cash_flow - abs(capital_expenditure)", ("operating_cash_flow", "capital_expenditure"), refs(("cash_flow", "operating_cash_flow"), ("cash_flow", "capital_expenditure")))
        put_amount("net_cash_flow_from_three_activities", "cash_flow", operating_cf + investing_cf + financing_cf if all(item is not None for item in (operating_cf, investing_cf, financing_cf)) else None, "operating_cash_flow + investing_cash_flow + financing_cash_flow", ("operating_cash_flow", "investing_cash_flow", "financing_cash_flow"), refs(("cash_flow", "operating_cash_flow"), ("cash_flow", "investing_cash_flow"), ("cash_flow", "financing_cash_flow")))
        put_ratio("operating_cash_flow_to_net_income", "cash_flow", operating_cf, net_income, "operating_cash_flow / net_income", ("operating_cash_flow", "net_income"), refs(("cash_flow", "operating_cash_flow"), ("income_statement", "net_income")))

        # Statement arithmetic is warning-only; it never rewrites source facts.
        if all(item is not None for item in (assets, liabilities, equity)):
            difference = assets - liabilities - equity
            if abs(difference) > self.balance_sheet_tolerance:
                warnings.append(f"balance_sheet_equation_difference:{difference}")
        if current_assets is not None and assets is not None and current_assets > assets:
            warnings.append("current_assets_exceed_total_assets")
        if current_liabilities is not None and liabilities is not None and current_liabilities > liabilities:
            warnings.append("current_liabilities_exceed_total_liabilities")
        if period_days is not None and identity.period_type == "quarterly" and not 70 <= period_days <= 110:
            warnings.append(f"quarter_duration_outside_expected_range:{period_days}")
        if period_days is not None and identity.period_type == "annual" and not 330 <= period_days <= 400:
            warnings.append(f"annual_duration_outside_expected_range:{period_days}")

        statement_values = {
            statement: {metric: str(fact.base_value) for metric, fact in sorted(mapping.items())}
            for statement, mapping in statement_maps.items()
        }
        fact_details = {
            statement: {metric: fact.to_dict() for metric, fact in sorted(mapping.items())}
            for statement, mapping in statement_maps.items()
        }
        return PeriodAnalysis(
            company_id=identity.company_id,
            company_name=company_name,
            source_id=identity.source_id,
            source_version=identity.source_version,
            currency=identity.currency,
            unit=identity.unit,
            is_synthetic=identity.is_synthetic,
            period_kind=identity.period_kind,
            period_type=identity.period_type,
            period_start=identity.period_start,
            period_end=identity.period_end,
            fiscal_year=identity.fiscal_year,
            fiscal_period=identity.fiscal_period,
            statements=statement_values,
            metrics=metrics,
            warnings=tuple(warnings),
            fact_details=fact_details,
        )

    @staticmethod
    def _get_comparable_value(period: PeriodAnalysis | None, metric: str) -> Decimal | None:
        if period is None:
            return None
        if metric == "gross_profit":
            direct = period.metrics.get("gross_profit")
            return direct.value if direct and direct.status == "calculated" else None
        if metric == "free_cash_flow":
            direct = period.metrics.get("free_cash_flow")
            return direct.value if direct and direct.status == "calculated" else None
        for statement in ("income_statement", "balance_sheet", "cash_flow"):
            value = period.statements.get(statement, {}).get(metric)
            if value is not None:
                return Decimal(value)
        return None

    @staticmethod
    def _comparable_references(period: PeriodAnalysis | None, metric: str) -> tuple[str, ...]:
        if period is None:
            return ()
        derived = period.metrics.get(metric)
        if derived and derived.source_references:
            return derived.source_references
        for statement in ("income_statement", "balance_sheet", "cash_flow"):
            detail = period.fact_details.get(statement, {}).get(metric)
            if detail:
                reference = detail.get("external_record_id") or (
                    f"{detail.get('source_id')}:{metric}:{detail.get('period_end')}"
                )
                return (str(reference),)
        return ()

    def _growth_metric(
        self,
        current: PeriodAnalysis,
        previous: PeriodAnalysis | None,
        source_metric: str,
        *,
        ambiguous: bool = False,
        comparator_candidates: Iterable[PeriodAnalysis] = (),
    ) -> MetricResult:
        name = f"{source_metric}_growth_yoy"
        unit = "ratio"
        formula = "(current_period_value - prior_year_same_fiscal_period_value) / abs(prior_year_same_fiscal_period_value)"
        current_refs = self._comparable_references(current, source_metric)
        if ambiguous:
            candidate_refs = tuple(
                reference
                for candidate in comparator_candidates
                for reference in self._comparable_references(candidate, source_metric)
            )
            refs = tuple(dict.fromkeys(current_refs + candidate_refs))
            return MetricResult(name, "growth", None, unit, formula, "not_computable", "more than one prior-year comparator matched; no arbitrary selection was made", (source_metric,), refs)
        if previous is None:
            return MetricResult(name, "growth", None, unit, formula, "not_computable", "matching prior-year same fiscal period is unavailable; adjacent quarters and YTD periods are not substituted", (source_metric,), current_refs)
        current_value = self._get_comparable_value(current, source_metric)
        prior_value = self._get_comparable_value(previous, source_metric)
        refs = tuple(dict.fromkeys(current_refs + self._comparable_references(previous, source_metric)))
        if current_value is None or prior_value is None:
            return MetricResult(name, "growth", None, unit, formula, "not_computable", f"{source_metric} is missing in the current or comparator period", (source_metric,), refs)
        if prior_value <= 0:
            return MetricResult(name, "growth", None, unit, formula, "not_computable", "prior-period base must be positive; zero/negative bases are not reported as percentage growth", (source_metric,), refs)
        value, reason = _safe_divide(current_value - prior_value, abs(prior_value))
        return MetricResult(name, "growth", value, unit, formula, "calculated" if reason is None else "not_computable", reason, (source_metric,), refs)
