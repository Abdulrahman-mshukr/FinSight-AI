from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
import re
from typing import Any, Mapping


class ValuationInputError(ValueError):
    """Raised when DCF inputs are incomplete or economically inconsistent."""


_MONETARY_TO_SHARE_SCALE = {
    "units": "shares",
    "thousands": "thousand_shares",
    "millions": "million_shares",
    "billions": "billion_shares",
}
_SCENARIO_ID = re.compile(r"^[a-z][a-z0-9_-]{1,31}$")


def _text(value: Any, field_name: str, *, maximum: int = 500) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValuationInputError(f"{field_name} is required and must be a non-empty string")
    result = value.strip()
    if len(result) > maximum:
        raise ValuationInputError(f"{field_name} exceeds {maximum} characters")
    return result


def _decimal(value: Any, field_name: str) -> Decimal:
    if isinstance(value, bool) or isinstance(value, float):
        raise ValuationInputError(f"{field_name} must be a decimal string, integer, or Decimal; binary floats are not accepted")
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValuationInputError(f"{field_name} must be a decimal value") from exc
    if not result.is_finite():
        raise ValuationInputError(f"{field_name} must be finite")
    return result


def _date(value: Any, field_name: str) -> date:
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value))
    except (TypeError, ValueError) as exc:
        raise ValuationInputError(f"{field_name} must be an ISO YYYY-MM-DD date") from exc


def _mapping(value: Any, field_name: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ValuationInputError(f"{field_name} must be a JSON object")
    return value


def _non_negative(value: Any, field_name: str) -> Decimal:
    result = _decimal(value, field_name)
    if result < 0:
        raise ValuationInputError(f"{field_name} must be non-negative")
    return result


@dataclass(frozen=True, slots=True)
class EquityBridge:
    cash_and_equivalents: Decimal
    total_debt: Decimal
    preferred_equity: Decimal
    non_controlling_interest: Decimal
    other_claims: Decimal

    @classmethod
    def from_mapping(cls, value: Any) -> "EquityBridge":
        row = _mapping(value, "equity_bridge")
        return cls(
            cash_and_equivalents=_non_negative(row.get("cash_and_equivalents", "0"), "equity_bridge.cash_and_equivalents"),
            total_debt=_non_negative(row.get("total_debt", "0"), "equity_bridge.total_debt"),
            preferred_equity=_non_negative(row.get("preferred_equity", "0"), "equity_bridge.preferred_equity"),
            non_controlling_interest=_non_negative(row.get("non_controlling_interest", "0"), "equity_bridge.non_controlling_interest"),
            other_claims=_non_negative(row.get("other_claims", "0"), "equity_bridge.other_claims"),
        )


@dataclass(frozen=True, slots=True)
class ForecastPeriod:
    fiscal_year: int
    fcff: Decimal
    assumption_note: str


@dataclass(frozen=True, slots=True)
class DCFScenario:
    scenario_id: str
    label: str
    wacc: Decimal
    terminal_growth_rate: Decimal
    forecast: tuple[ForecastPeriod, ...]


@dataclass(frozen=True, slots=True)
class SensitivityAssumptions:
    wacc_step: Decimal
    terminal_growth_step: Decimal


@dataclass(frozen=True, slots=True)
class DCFValuationRequest:
    schema_version: int
    valuation_id: str
    company_id: str
    company_name: str
    valuation_date: date
    currency: str
    monetary_scale: str
    share_scale: str
    diluted_shares: Decimal
    equity_bridge: EquityBridge
    forecast_basis: str
    forecast_basis_description: str
    terminal_value_method: str
    discounting_convention: str
    scenarios: tuple[DCFScenario, ...]
    sensitivity: SensitivityAssumptions
    prepared_by: str
    assumption_notes: str
    historical_data_references: tuple[str, ...]
    is_synthetic: bool

    @classmethod
    def from_mapping(cls, payload: Any) -> "DCFValuationRequest":
        row = _mapping(payload, "input")
        if row.get("schema_version") != 1:
            raise ValuationInputError("schema_version must equal 1")

        company = _mapping(row.get("company"), "company")
        company_id = _text(company.get("company_id"), "company.company_id", maximum=100)
        company_name = _text(company.get("company_name"), "company.company_name", maximum=300)
        valuation_id = _text(row.get("valuation_id"), "valuation_id", maximum=120)
        valuation_date = _date(row.get("valuation_date"), "valuation_date")

        currency = _text(row.get("currency"), "currency", maximum=3).upper()
        if len(currency) != 3 or not currency.isalpha() or currency != currency.upper():
            raise ValuationInputError("currency must be a three-letter uppercase alphabetic code")

        monetary_scale = _text(row.get("monetary_scale"), "monetary_scale", maximum=20).lower()
        if monetary_scale not in _MONETARY_TO_SHARE_SCALE:
            raise ValuationInputError("monetary_scale must be units, thousands, millions, or billions")
        share_scale = _text(row.get("share_scale"), "share_scale", maximum=30).lower()
        expected_share_scale = _MONETARY_TO_SHARE_SCALE[monetary_scale]
        if share_scale != expected_share_scale:
            raise ValuationInputError(
                f"share_scale must be '{expected_share_scale}' when monetary_scale is '{monetary_scale}'"
            )

        diluted_shares = _decimal(row.get("diluted_shares"), "diluted_shares")
        if diluted_shares <= 0:
            raise ValuationInputError("diluted_shares must be greater than zero")

        bridge = EquityBridge.from_mapping(row.get("equity_bridge"))
        methodology = _mapping(row.get("methodology"), "methodology")
        forecast_basis = _text(methodology.get("forecast_cash_flow_basis"), "methodology.forecast_cash_flow_basis", maximum=20).upper()
        if forecast_basis != "FCFF":
            raise ValuationInputError("this release supports FCFF only; FCFE and unclassified cash flows are not accepted")
        forecast_basis_description = _text(methodology.get("forecast_basis_description"), "methodology.forecast_basis_description", maximum=2000)
        terminal_value_method = _text(methodology.get("terminal_value_method"), "methodology.terminal_value_method", maximum=30).upper()
        if terminal_value_method != "GORDON_GROWTH":
            raise ValuationInputError("terminal_value_method must be GORDON_GROWTH")
        discounting_convention = _text(methodology.get("discounting_convention"), "methodology.discounting_convention", maximum=30).upper()
        if discounting_convention != "YEAR_END":
            raise ValuationInputError("discounting_convention must be YEAR_END")

        raw_scenarios = row.get("scenarios")
        if not isinstance(raw_scenarios, list) or not 1 <= len(raw_scenarios) <= 10:
            raise ValuationInputError("scenarios must contain between 1 and 10 scenario objects")
        scenarios: list[DCFScenario] = []
        seen_ids: set[str] = set()
        for scenario_index, raw_scenario in enumerate(raw_scenarios, start=1):
            scenario = _mapping(raw_scenario, f"scenarios[{scenario_index - 1}]")
            scenario_id = _text(scenario.get("scenario_id"), f"scenarios[{scenario_index - 1}].scenario_id", maximum=32).lower()
            if not _SCENARIO_ID.fullmatch(scenario_id):
                raise ValuationInputError("scenario_id must start with a lowercase letter and contain only lowercase letters, digits, '_' or '-'")
            if scenario_id in seen_ids:
                raise ValuationInputError(f"duplicate scenario_id: {scenario_id}")
            seen_ids.add(scenario_id)
            label = _text(scenario.get("label"), f"scenarios[{scenario_index - 1}].label", maximum=80)
            wacc = _decimal(scenario.get("wacc"), f"scenarios[{scenario_index - 1}].wacc")
            terminal_growth = _decimal(scenario.get("terminal_growth_rate"), f"scenarios[{scenario_index - 1}].terminal_growth_rate")
            if wacc <= 0:
                raise ValuationInputError(f"scenario '{scenario_id}' WACC must be greater than zero")
            if terminal_growth <= -1:
                raise ValuationInputError(f"scenario '{scenario_id}' terminal_growth_rate must be greater than -1")
            if wacc <= terminal_growth:
                raise ValuationInputError(f"scenario '{scenario_id}' WACC must be greater than terminal growth")

            raw_forecast = scenario.get("forecast")
            if not isinstance(raw_forecast, list) or not 1 <= len(raw_forecast) <= 20:
                raise ValuationInputError(f"scenario '{scenario_id}' forecast must contain between 1 and 20 annual periods")
            forecast: list[ForecastPeriod] = []
            years: list[int] = []
            for period_index, raw_period in enumerate(raw_forecast, start=1):
                period = _mapping(raw_period, f"scenario '{scenario_id}' forecast[{period_index - 1}]")
                year_raw = period.get("fiscal_year")
                if isinstance(year_raw, bool):
                    raise ValuationInputError("forecast fiscal_year must be an integer")
                try:
                    fiscal_year = int(year_raw)
                except (TypeError, ValueError) as exc:
                    raise ValuationInputError("forecast fiscal_year must be an integer") from exc
                if fiscal_year != year_raw and str(fiscal_year) != str(year_raw):
                    raise ValuationInputError("forecast fiscal_year must be an integer")
                if not 1900 <= fiscal_year <= 2200:
                    raise ValuationInputError("forecast fiscal_year must be between 1900 and 2200")
                years.append(fiscal_year)
                fcff = _decimal(period.get("fcff"), f"scenario '{scenario_id}' forecast[{period_index - 1}].fcff")
                note_raw = period.get("assumption_note", "")
                if not isinstance(note_raw, str):
                    raise ValuationInputError("assumption_note must be a string")
                if len(note_raw) > 1000:
                    raise ValuationInputError("assumption_note exceeds 1000 characters")
                forecast.append(ForecastPeriod(fiscal_year, fcff, note_raw.strip()))
            if years[0] <= valuation_date.year:
                raise ValuationInputError(f"scenario '{scenario_id}' first forecast fiscal year must be after the valuation year")
            if any(right != left + 1 for left, right in zip(years, years[1:])):
                raise ValuationInputError(f"scenario '{scenario_id}' forecast fiscal years must be consecutive and ascending")
            scenarios.append(DCFScenario(scenario_id, label, wacc, terminal_growth, tuple(forecast)))

        raw_sensitivity = row.get("sensitivity", {})
        sensitivity_row = _mapping(raw_sensitivity, "sensitivity")
        sensitivity = SensitivityAssumptions(
            wacc_step=_decimal(sensitivity_row.get("wacc_step", "0.005"), "sensitivity.wacc_step"),
            terminal_growth_step=_decimal(sensitivity_row.get("terminal_growth_step", "0.005"), "sensitivity.terminal_growth_step"),
        )
        if sensitivity.wacc_step <= 0 or sensitivity.terminal_growth_step <= 0:
            raise ValuationInputError("sensitivity steps must be greater than zero")

        provenance = _mapping(row.get("provenance"), "provenance")
        prepared_by = _text(provenance.get("prepared_by"), "provenance.prepared_by", maximum=200)
        assumption_notes = _text(provenance.get("assumption_notes"), "provenance.assumption_notes", maximum=4000)
        raw_references = provenance.get("historical_data_references", [])
        if not isinstance(raw_references, list) or any(not isinstance(item, str) or not item.strip() for item in raw_references):
            raise ValuationInputError("provenance.historical_data_references must be a list of non-empty strings")
        if len(raw_references) > 50:
            raise ValuationInputError("provenance.historical_data_references must contain no more than 50 entries")
        references = tuple(item.strip()[:1000] for item in raw_references)
        synthetic_raw = provenance.get("is_synthetic", False)
        if not isinstance(synthetic_raw, bool):
            raise ValuationInputError("provenance.is_synthetic must be a boolean")

        return cls(
            schema_version=1,
            valuation_id=valuation_id,
            company_id=company_id,
            company_name=company_name,
            valuation_date=valuation_date,
            currency=currency,
            monetary_scale=monetary_scale,
            share_scale=share_scale,
            diluted_shares=diluted_shares,
            equity_bridge=bridge,
            forecast_basis=forecast_basis,
            forecast_basis_description=forecast_basis_description,
            terminal_value_method=terminal_value_method,
            discounting_convention=discounting_convention,
            scenarios=tuple(scenarios),
            sensitivity=sensitivity,
            prepared_by=prepared_by,
            assumption_notes=assumption_notes,
            historical_data_references=references,
            is_synthetic=synthetic_raw,
        )
