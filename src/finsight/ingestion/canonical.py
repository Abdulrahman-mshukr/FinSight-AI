from __future__ import annotations

from decimal import Decimal
from typing import Any


# Curated, versioned US-GAAP concept aliases. This is a starter mapping, not an assertion
# that every issuer reports every concept or that custom taxonomies are comparable.
STATEMENT_CONCEPTS: dict[str, dict[str, tuple[str, ...]]] = {
    "income_statement": {
        "revenue": ("RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet"),
        "cost_of_revenue": ("CostOfRevenue", "CostOfGoodsAndServicesSold"),
        "gross_profit": ("GrossProfit",),
        "operating_income": ("OperatingIncomeLoss",),
        "net_income": ("NetIncomeLoss", "ProfitLoss"),
        "basic_eps": ("EarningsPerShareBasic",),
        "diluted_eps": ("EarningsPerShareDiluted",),
    },
    "balance_sheet": {
        "cash_and_equivalents": ("CashAndCashEquivalentsAtCarryingValue",),
        "current_assets": ("AssetsCurrent",),
        "assets": ("Assets",),
        "current_liabilities": ("LiabilitiesCurrent",),
        "liabilities": ("Liabilities",),
        "stockholders_equity": ("StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"),
        "inventory": ("InventoryNet",),
        "accounts_receivable": ("AccountsReceivableNetCurrent",),
    },
    "cash_flow": {
        "operating_cash_flow": ("NetCashProvidedByUsedInOperatingActivities",),
        "investing_cash_flow": ("NetCashProvidedByUsedInInvestingActivities",),
        "financing_cash_flow": ("NetCashProvidedByUsedInFinancingActivities",),
        "capital_expenditure": ("PaymentsToAcquirePropertyPlantAndEquipment",),
        "depreciation_amortization": ("DepreciationDepletionAndAmortization",),
    },
}


def build_concept_lookup() -> dict[str, tuple[str, str]]:
    lookup: dict[str, tuple[str, str]] = {}
    for statement, metrics in STATEMENT_CONCEPTS.items():
        for metric, concepts in metrics.items():
            for concept in concepts:
                lookup.setdefault(concept, (statement, metric))
    return lookup


CONCEPT_LOOKUP = build_concept_lookup()
MAPPING_VERSION = "us-gaap-starter-v1"


def map_xbrl_concept(taxonomy: str, concept: str) -> tuple[str, str] | None:
    if taxonomy != "us-gaap":
        return None
    return CONCEPT_LOOKUP.get(concept)


def apply_reported_scale(value: Decimal, scale: int) -> Decimal:
    """Convert reported display scale into base units; never infer scale implicitly."""
    if not value.is_finite() or not -18 <= scale <= 18:
        raise ValueError("value must be finite and scale must be between -18 and 18")
    return value * (Decimal(10) ** scale)


def normalize_source_label(value: Any) -> str:
    return " ".join(str(value or "").strip().split())
