from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any
import re


class RiskInputError(ValueError):
    """Raised when a risk-analysis request violates the input contract."""


_PERIODS_PER_YEAR = {"DAILY": 252, "WEEKLY": 52, "MONTHLY": 12}
_SERIES_KINDS = {"PORTFOLIO_NAV", "TOTAL_RETURN_INDEX"}


def _decimal_string(value: Any, field: str) -> Decimal:
    if not isinstance(value, str):
        raise RiskInputError(f"{field} must be a decimal string; binary floats/numbers are rejected.")
    if not re.fullmatch(r"[+]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)", value):
        raise RiskInputError(f"{field} must use a plain decimal-string format without exponent notation.")
    try:
        number = Decimal(value)
    except (InvalidOperation, ValueError) as exc:
        raise RiskInputError(f"{field} must be a valid decimal string.") from exc
    if not number.is_finite():
        raise RiskInputError(f"{field} must be finite.")
    return number


@dataclass(frozen=True)
class Observation:
    date: date
    value: Decimal


@dataclass(frozen=True)
class RiskAnalysisRequest:
    series_id: str
    series_name: str
    series_kind: str
    currency: str
    frequency: str
    observations: tuple[Observation, ...]
    confidence_levels: tuple[float, ...]
    forecast_horizon: int
    backtest_fraction: float
    var_lookback: int
    is_synthetic: bool

    @property
    def periods_per_year(self) -> int:
        return _PERIODS_PER_YEAR[self.frequency]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "RiskAnalysisRequest":
        if not isinstance(data, dict):
            raise RiskInputError("The root input must be a JSON object.")
        allowed = {"schema_version", "series_id", "series_name", "series_kind", "currency", "frequency", "observations", "confidence_levels", "forecast_horizon", "backtest_fraction", "var_lookback", "is_synthetic"}
        unknown = sorted(set(data) - allowed)
        if unknown:
            raise RiskInputError(f"Unsupported input properties: {unknown}.")
        schema_version = data.get("schema_version")
        if isinstance(schema_version, bool) or not isinstance(schema_version, int) or schema_version != 1:
            raise RiskInputError("schema_version must be the integer 1.")

        series_id = data.get("series_id")
        series_name = data.get("series_name")
        if not isinstance(series_id, str) or not series_id.strip() or len(series_id.strip()) > 100:
            raise RiskInputError("series_id is required and must not exceed 100 characters.")
        if not isinstance(series_name, str) or not series_name.strip() or len(series_name.strip()) > 200:
            raise RiskInputError("series_name is required and must not exceed 200 characters.")

        series_kind = data.get("series_kind")
        if series_kind not in _SERIES_KINDS:
            raise RiskInputError(f"series_kind must be one of {sorted(_SERIES_KINDS)}.")

        currency = data.get("currency")
        if not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency):
            raise RiskInputError("currency must be a three-letter uppercase currency code.")

        frequency = data.get("frequency")
        if frequency not in _PERIODS_PER_YEAR:
            raise RiskInputError(f"frequency must be one of {sorted(_PERIODS_PER_YEAR)}.")

        raw_observations = data.get("observations")
        if not isinstance(raw_observations, list) or len(raw_observations) < 40:
            raise RiskInputError("At least 40 dated observations are required for the Part 07 MVP.")

        observations: list[Observation] = []
        previous_date: date | None = None
        for index, item in enumerate(raw_observations):
            if not isinstance(item, dict):
                raise RiskInputError(f"observations[{index}] must be an object.")
            if set(item) != {"date", "value"}:
                raise RiskInputError(f"observations[{index}] must contain only date and value.")
            raw_date = item.get("date", "")
            if not isinstance(raw_date, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw_date):
                raise RiskInputError(f"observations[{index}].date must be YYYY-MM-DD.")
            try:
                observed_date = date.fromisoformat(raw_date)
            except (TypeError, ValueError) as exc:
                raise RiskInputError(f"observations[{index}].date must be YYYY-MM-DD.") from exc
            value = _decimal_string(item.get("value"), f"observations[{index}].value")
            if value <= 0:
                raise RiskInputError(f"observations[{index}].value must be greater than zero.")
            if previous_date is not None and observed_date <= previous_date:
                raise RiskInputError("Observation dates must be strictly increasing and unique.")
            observations.append(Observation(observed_date, value))
            previous_date = observed_date

        confidence_levels = data.get("confidence_levels", [0.95, 0.99])
        if not isinstance(confidence_levels, list) or not confidence_levels:
            raise RiskInputError("confidence_levels must be a non-empty list.")
        parsed_levels: list[float] = []
        for level in confidence_levels:
            if isinstance(level, bool) or not isinstance(level, (int, float)):
                raise RiskInputError("Each confidence level must be numeric (for example 0.95).")
            try:
                parsed = float(level)
            except (TypeError, ValueError) as exc:
                raise RiskInputError("Invalid confidence level.") from exc
            if not 0.5 < parsed < 1.0:
                raise RiskInputError("Confidence levels must be greater than 0.50 and less than 1.00.")
            if parsed in parsed_levels:
                raise RiskInputError("Confidence levels must not contain duplicates.")
            parsed_levels.append(parsed)

        horizon = data.get("forecast_horizon", 5)
        if isinstance(horizon, bool) or not isinstance(horizon, int) or not 1 <= horizon <= 20:
            raise RiskInputError("forecast_horizon must be an integer from 1 to 20.")

        backtest_fraction = data.get("backtest_fraction", 0.25)
        if isinstance(backtest_fraction, bool) or not isinstance(backtest_fraction, (int, float)):
            raise RiskInputError("backtest_fraction must be numeric.")
        backtest_fraction = float(backtest_fraction)
        if not 0.10 <= backtest_fraction <= 0.40:
            raise RiskInputError("backtest_fraction must be between 0.10 and 0.40.")

        var_lookback = data.get("var_lookback", 60)
        if isinstance(var_lookback, bool) or not isinstance(var_lookback, int) or not 20 <= var_lookback <= 500:
            raise RiskInputError("var_lookback must be an integer from 20 to 500.")

        if "is_synthetic" not in data:
            raise RiskInputError("is_synthetic is required.")
        is_synthetic = data["is_synthetic"]
        if not isinstance(is_synthetic, bool):
            raise RiskInputError("is_synthetic must be a boolean.")

        return cls(
            series_id=series_id.strip(),
            series_name=series_name.strip(),
            series_kind=series_kind,
            currency=currency,
            frequency=frequency,
            observations=tuple(observations),
            confidence_levels=tuple(parsed_levels),
            forecast_horizon=horizon,
            backtest_fraction=backtest_fraction,
            var_lookback=var_lookback,
            is_synthetic=is_synthetic,
        )
