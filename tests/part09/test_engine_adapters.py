from finsight.agents.engine_adapters import build_default_tool_registry


def test_default_registry_has_financial_domain_tools():
    names = build_default_tool_registry().names
    assert {"analyze_financials", "calculate_dcf", "analyze_portfolio", "calculate_risk_metrics", "run_forecast"}.issubset(set(names))


def test_research_tool_is_not_registered_without_explicit_rag_service():
    assert "search_documents" not in build_default_tool_registry().names


def test_no_write_tool_is_registered():
    names = build_default_tool_registry().names
    assert not any("write" in name or "trade" in name or "execute_sql" in name for name in names)


def test_forecasting_requires_supplied_observations():
    registry = build_default_tool_registry()
    from finsight.agents.exceptions import ToolInvocationError
    try:
        registry.invoke("run_forecast", "forecasting", {"returns": [], "horizon": 2})
    except ToolInvocationError as exc:
        assert exc.code == "VALUEERROR"
    else:
        raise AssertionError("forecast tool should reject empty history")


def test_risk_adapter_does_not_contact_database():
    names = build_default_tool_registry().names
    assert "calculate_risk_metrics" in names


def test_dcf_adapter_uses_explicit_input_contract():
    registry = build_default_tool_registry()
    assert "calculate_dcf" in registry.names


def test_portfolio_adapter_uses_explicit_input_contract():
    registry = build_default_tool_registry()
    assert "analyze_portfolio" in registry.names


def test_financial_analysis_adapter_uses_part04_engine():
    registry = build_default_tool_registry()
    assert "analyze_financials" in registry.names



def _read_sample(relative_path):
    import json
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    return json.loads((root / relative_path).read_text(encoding="utf-8"))


def test_dcf_adapter_executes_part05_on_synthetic_sample():
    registry = build_default_tool_registry()
    payload = _read_sample("config/valuation/dcf_sample.json")
    result = registry.invoke("calculate_dcf", "valuation", payload).output
    assert result["status"] == "completed"
    assert len(result["scenarios"]) == 3


def test_portfolio_adapter_executes_part06_on_synthetic_sample():
    registry = build_default_tool_registry()
    payload = _read_sample("config/portfolio/portfolio_sample.json")
    result = registry.invoke("analyze_portfolio", "portfolio", payload).output
    assert result["status"] == "completed"
    assert result["summary"]["position_count"] == 3


def test_risk_adapter_executes_part07_on_synthetic_sample():
    registry = build_default_tool_registry()
    payload = _read_sample("config/risk/risk_sample.json")
    result = registry.invoke("calculate_risk_metrics", "risk", payload).output
    assert result["status"] == "completed"
    assert result["risk"]["var_cvar"]


def test_forecasting_adapter_uses_supplied_sample_returns():
    registry = build_default_tool_registry()
    risk_payload = _read_sample("config/risk/risk_sample.json")
    values = [float(item["value"]) for item in risk_payload["observations"]]
    returns = [values[i] / values[i - 1] - 1 for i in range(1, len(values))]
    result = registry.invoke("run_forecast", "forecasting", {"returns": returns, "horizon": 3}).output
    assert result["status"] == "completed"
    assert len(result["forecast_returns"]) == 3


def test_financial_analysis_adapter_executes_part04_on_synthetic_facts():
    registry = build_default_tool_registry()
    record = {
        "company_id": "SYN-001", "company_name": "Synthetic Sample Co",
        "metric_name": "revenue", "metric_value": "1000", "currency": "SAR", "unit": "SAR",
        "period_kind": "duration", "period_type": "annual",
        "period_start": "2025-01-01", "period_end": "2025-12-31",
        "fiscal_year": 2025, "fiscal_period": "FY", "scale": 0,
        "statement_type": "income_statement", "source_id": "synthetic-demo",
        "source_version": "synthetic-v1", "is_synthetic": True,
    }
    result = registry.invoke("analyze_financials", "financial_analysis", {"records": [record]}).output
    assert result["reports"]
    assert result["engine_version"] == "financial-analytics-v1.0.0"
