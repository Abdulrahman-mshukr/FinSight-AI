from __future__ import annotations

from decimal import Decimal, ROUND_HALF_EVEN, localcontext
from typing import Any

from .models import DCFScenario, DCFValuationRequest, ValuationInputError


MODEL_VERSION = "dcf-1.0.0"


def _decimal_text(value: Decimal) -> str:
    return format(value, "f")


def _discount_factor(wacc: Decimal, period: int) -> Decimal:
    return Decimal("1") / ((Decimal("1") + wacc) ** period)


def _calculate_value_components(
    scenario: DCFScenario,
    cash: Decimal,
    debt: Decimal,
    preferred: Decimal,
    non_controlling: Decimal,
    other_claims: Decimal,
    diluted_shares: Decimal,
) -> dict[str, Decimal]:
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_EVEN
        pv_forecast = Decimal("0")
        for index, period in enumerate(scenario.forecast, start=1):
            pv_forecast += period.fcff * _discount_factor(scenario.wacc, index)
        final_fcff = scenario.forecast[-1].fcff
        terminal_fcff = final_fcff * (Decimal("1") + scenario.terminal_growth_rate)
        terminal_value = terminal_fcff / (scenario.wacc - scenario.terminal_growth_rate)
        terminal_discount_factor = _discount_factor(scenario.wacc, len(scenario.forecast))
        pv_terminal = terminal_value * terminal_discount_factor
        enterprise_value = pv_forecast + pv_terminal
        equity_value = enterprise_value + cash - debt - preferred - non_controlling - other_claims
        per_share = equity_value / diluted_shares
        return {
            "pv_forecast": +pv_forecast,
            "terminal_fcff": +terminal_fcff,
            "terminal_value": +terminal_value,
            "terminal_discount_factor": +terminal_discount_factor,
            "pv_terminal": +pv_terminal,
            "enterprise_value": +enterprise_value,
            "equity_value": +equity_value,
            "value_per_share": +per_share,
        }


class DCFValuationEngine:
    """Deterministic FCFF discounted-cash-flow model using explicit user inputs only."""

    def calculate(self, request: DCFValuationRequest, *, input_sha256: str | None = None) -> dict[str, Any]:
        if not isinstance(request, DCFValuationRequest):
            raise ValuationInputError("request must be a validated DCFValuationRequest")
        with localcontext() as ctx:
            ctx.prec = 50
            ctx.rounding = ROUND_HALF_EVEN
            bridge = request.equity_bridge
            scenario_results: list[dict[str, Any]] = []
            for scenario in request.scenarios:
                period_results: list[dict[str, Any]] = []
                for index, period in enumerate(scenario.forecast, start=1):
                    factor = _discount_factor(scenario.wacc, index)
                    present_value = period.fcff * factor
                    period_results.append({
                        "period": index,
                        "fiscal_year": period.fiscal_year,
                        "fcff": _decimal_text(period.fcff),
                        "discount_factor": _decimal_text(factor),
                        "present_value": _decimal_text(present_value),
                        "assumption_note": period.assumption_note,
                    })
                components = _calculate_value_components(
                    scenario,
                    bridge.cash_and_equivalents,
                    bridge.total_debt,
                    bridge.preferred_equity,
                    bridge.non_controlling_interest,
                    bridge.other_claims,
                    request.diluted_shares,
                )
                warnings: list[str] = []
                if any(period.fcff < 0 for period in scenario.forecast):
                    warnings.append("One or more forecast FCFF amounts are negative; the model computes them without adjustment.")
                if components["terminal_value"] < 0:
                    warnings.append("Terminal value is negative because the final forecast FCFF is negative.")
                if components["equity_value"] < 0:
                    warnings.append("Implied equity value is negative after the stated equity-bridge adjustments.")
                if components["enterprise_value"] > 0 and components["pv_terminal"] / components["enterprise_value"] > Decimal("0.75"):
                    warnings.append("Present value of terminal value exceeds 75% of enterprise value; review terminal assumptions and sensitivity.")

                sensitivity = self._sensitivity(
                    scenario=scenario,
                    request=request,
                    cash=bridge.cash_and_equivalents,
                    debt=bridge.total_debt,
                    preferred=bridge.preferred_equity,
                    non_controlling=bridge.non_controlling_interest,
                    other_claims=bridge.other_claims,
                )
                scenario_results.append({
                    "scenario_id": scenario.scenario_id,
                    "label": scenario.label,
                    "wacc": _decimal_text(scenario.wacc),
                    "terminal_growth_rate": _decimal_text(scenario.terminal_growth_rate),
                    "forecast_periods": period_results,
                    "present_value_explicit_fcff": _decimal_text(components["pv_forecast"]),
                    "terminal_fcff": _decimal_text(components["terminal_fcff"]),
                    "terminal_value": _decimal_text(components["terminal_value"]),
                    "terminal_discount_factor": _decimal_text(components["terminal_discount_factor"]),
                    "present_value_terminal_value": _decimal_text(components["pv_terminal"]),
                    "enterprise_value": _decimal_text(components["enterprise_value"]),
                    "equity_bridge": {
                        "cash_and_equivalents": _decimal_text(bridge.cash_and_equivalents),
                        "total_debt": _decimal_text(bridge.total_debt),
                        "preferred_equity": _decimal_text(bridge.preferred_equity),
                        "non_controlling_interest": _decimal_text(bridge.non_controlling_interest),
                        "other_claims": _decimal_text(bridge.other_claims),
                    },
                    "equity_value": _decimal_text(components["equity_value"]),
                    "diluted_shares": _decimal_text(request.diluted_shares),
                    "share_unit": request.share_scale,
                    "value_per_share": _decimal_text(components["value_per_share"]),
                    "per_share_display_unit": f"{request.currency}/share",
                    "currency": request.currency,
                    "monetary_scale": request.monetary_scale,
                    "warnings": warnings,
                    "sensitivity_analysis": sensitivity,
                })

            return {
                "schema_version": 1,
                "model_version": MODEL_VERSION,
                "status": "completed",
                "valuation": {
                    "valuation_id": request.valuation_id,
                    "company": {"company_id": request.company_id, "company_name": request.company_name},
                    "valuation_date": request.valuation_date.isoformat(),
                    "currency": request.currency,
                    "monetary_scale": request.monetary_scale,
                    "share_scale": request.share_scale,
                    "forecast_cash_flow_basis": request.forecast_basis,
                    "forecast_basis_description": request.forecast_basis_description,
                    "terminal_value_method": request.terminal_value_method,
                    "discounting_convention": request.discounting_convention,
                    "is_synthetic": request.is_synthetic,
                },
                "provenance": {
                    "prepared_by": request.prepared_by,
                    "assumption_notes": request.assumption_notes,
                    "historical_data_references": list(request.historical_data_references),
                    "input_sha256": input_sha256,
                },
                "calculation_policy": {
                    "decimal_precision_significant_digits": 50,
                    "rounding_mode": "ROUND_HALF_EVEN",
                    "binary_floating_point": False,
                    "automatic_forecasting": False,
                    "database": "NOT_CONNECTED",
                    "network": "NOT_USED",
                },
                "scenarios": scenario_results,
                "disclaimer": "Model output is a mechanical valuation calculation based solely on supplied FCFF forecasts and assumptions. It is not an investment recommendation or assurance of value.",
            }

    def _sensitivity(
        self,
        *,
        scenario: DCFScenario,
        request: DCFValuationRequest,
        cash: Decimal,
        debt: Decimal,
        preferred: Decimal,
        non_controlling: Decimal,
        other_claims: Decimal,
    ) -> dict[str, Any]:
        cells: list[dict[str, str]] = []
        with localcontext() as ctx:
            ctx.prec = 50
            ctx.rounding = ROUND_HALF_EVEN
            for wacc_offset in (-1, 0, 1):
                wacc = scenario.wacc + (request.sensitivity.wacc_step * wacc_offset)
                for growth_offset in (-1, 0, 1):
                    growth = scenario.terminal_growth_rate + (request.sensitivity.terminal_growth_step * growth_offset)
                    if wacc <= 0 or growth <= -1 or wacc <= growth:
                        cells.append({
                            "wacc": _decimal_text(wacc),
                            "terminal_growth_rate": _decimal_text(growth),
                            "status": "not_computable",
                            "reason": "WACC must be positive and greater than terminal growth, which must be greater than -1.",
                        })
                        continue
                    adjusted = DCFScenario(
                        scenario_id=scenario.scenario_id,
                        label=scenario.label,
                        wacc=wacc,
                        terminal_growth_rate=growth,
                        forecast=scenario.forecast,
                    )
                    values = _calculate_value_components(
                        adjusted, cash, debt, preferred, non_controlling, other_claims, request.diluted_shares
                    )
                    cells.append({
                        "wacc": _decimal_text(wacc),
                        "terminal_growth_rate": _decimal_text(growth),
                        "status": "computed",
                        "enterprise_value": _decimal_text(values["enterprise_value"]),
                        "equity_value": _decimal_text(values["equity_value"]),
                        "value_per_share": _decimal_text(values["value_per_share"]),
                    })
        return {
            "wacc_step": _decimal_text(request.sensitivity.wacc_step),
            "terminal_growth_step": _decimal_text(request.sensitivity.terminal_growth_step),
            "cells": cells,
        }
