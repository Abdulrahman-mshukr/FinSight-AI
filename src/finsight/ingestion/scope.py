from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class DataScopeError(ValueError):
    pass


def load_data_scope(project_root: Path) -> dict[str, Any]:
    path = Path(project_root) / "config" / "financial_data" / "company_universe.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise DataScopeError(f"Cannot load financial data scope: {exc}") from exc
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise DataScopeError("Unsupported company-universe schema")
    if data.get("company_selection", {}).get("mode") != "explicit_per_ingestion":
        raise DataScopeError("Company selection must remain explicit per ingestion")
    if data.get("company_selection", {}).get("allow_wildcards") is not False:
        raise DataScopeError("Wildcard company selection is forbidden")
    if data.get("coverage_claims", {}).get("claim_full_market_coverage") is not False:
        raise DataScopeError("Full-market coverage cannot be claimed by this MVP")
    return data


def validate_company_selection(scope: dict[str, Any], market: str, identifiers: list[str]) -> list[str]:
    if not identifiers or any(not isinstance(value, str) or not value.strip() for value in identifiers):
        raise DataScopeError("At least one explicit company identifier is required")
    if len(set(value.strip() for value in identifiers)) != len(identifiers):
        raise DataScopeError("Company identifiers must be unique")
    markets = scope.get("markets", {})
    config = markets.get(market)
    if not config or not config.get("enabled_for_selection", False):
        raise DataScopeError(f"Market '{market}' is not enabled in the approved data-scope profile")
    normalized = [value.strip() for value in identifiers]
    if any(value in {"*", "?"} or any(char in value for char in "*?[]") for value in normalized):
        raise DataScopeError("Wildcard company identifiers are forbidden")
    if market == "US":
        import re
        if any(not re.fullmatch(r"\d{1,10}", value) for value in normalized):
            raise DataScopeError("US issuers must be selected by explicit 1-10 digit CIK")
        normalized = [value.zfill(10) for value in normalized]
    return normalized
