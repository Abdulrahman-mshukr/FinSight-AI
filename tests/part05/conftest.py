from __future__ import annotations

import copy

import pytest


@pytest.fixture
def dcf_payload():
    return {
        "schema_version": 1,
        "valuation_id": "ACME-DCF-2027-BASE",
        "company": {"company_id": "ACME", "company_name": "Acme Synthetic Holdings"},
        "valuation_date": "2026-12-03",
        "currency": "SAR",
        "monetary_scale": "millions",
        "share_scale": "million_shares",
        "diluted_shares": "120",
        "equity_bridge": {
            "cash_and_equivalents": "150",
            "total_debt": "400",
            "preferred_equity": "0",
            "non_controlling_interest": "0",
            "other_claims": "0",
        },
        "methodology": {
            "forecast_cash_flow_basis": "FCFF",
            "forecast_basis_description": "Explicitly modelled annual free cash flow to the firm; not copied from Part 04 operating-cash-flow-less-capex metric.",
            "terminal_value_method": "GORDON_GROWTH",
            "discounting_convention": "YEAR_END",
        },
        "scenarios": [
            {
                "scenario_id": "base",
                "label": "Base case",
                "wacc": "0.10",
                "terminal_growth_rate": "0.03",
                "forecast": [
                    {"fiscal_year": 2027, "fcff": "100", "assumption_note": "Synthetic FCFF input."},
                    {"fiscal_year": 2028, "fcff": "110", "assumption_note": "Synthetic FCFF input."},
                    {"fiscal_year": 2029, "fcff": "121", "assumption_note": "Synthetic FCFF input."},
                ],
            },
            {
                "scenario_id": "bear",
                "label": "Bear case",
                "wacc": "0.12",
                "terminal_growth_rate": "0.02",
                "forecast": [
                    {"fiscal_year": 2027, "fcff": "80"},
                    {"fiscal_year": 2028, "fcff": "82"},
                    {"fiscal_year": 2029, "fcff": "84"},
                ],
            },
        ],
        "sensitivity": {"wacc_step": "0.005", "terminal_growth_step": "0.005"},
        "provenance": {
            "prepared_by": "FinSight AI synthetic demonstration",
            "assumption_notes": "All forecast values and assumptions are illustrative only and are not issuer data or investment advice.",
            "historical_data_references": ["synthetic-fixture-v1"],
            "is_synthetic": True,
        },
    }


@pytest.fixture
def copied_payload(dcf_payload):
    return copy.deepcopy(dcf_payload)
