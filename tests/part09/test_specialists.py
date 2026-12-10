from finsight.agents.base import AgentContext
from finsight.agents.specialists import (
    FinancialAnalysisAgent, FinancialResearchAgent, ValuationAgent,
    PortfolioAgent, RiskAgent, ForecastingAgent,
)
from finsight.agents.tool_registry import ToolDefinition, ToolRegistry


def context():
    return AgentContext(run_id="run-1", request_id="req-1", question="test", locale="en-GB")


def tools_for(name, handler=lambda payload: {"status": "ok"}):
    registry = ToolRegistry()
    mapping = {
        "financial_research": "search_documents", "financial_analysis": "analyze_financials",
        "valuation": "calculate_dcf", "portfolio": "analyze_portfolio",
        "risk": "calculate_risk_metrics", "forecasting": "run_forecast",
    }
    registry.register(ToolDefinition(mapping[name], "test", handler, allowed_agents=frozenset({name})))
    return registry


def test_research_agent_calls_only_search_tool():
    result = FinancialResearchAgent().execute({"query": "revenue"}, context(), tools_for("financial_research"))
    assert result.status == "succeeded"


def test_financial_analysis_agent_calls_part04_adapter_tool():
    result = FinancialAnalysisAgent().execute({"records": [{}]}, context(), tools_for("financial_analysis"))
    assert result.status == "succeeded"


def test_valuation_agent_calls_dcf_tool():
    result = ValuationAgent().execute({"schema_version": 1}, context(), tools_for("valuation"))
    assert result.status == "succeeded"


def test_portfolio_agent_calls_portfolio_tool():
    result = PortfolioAgent().execute({"portfolio_id": "p"}, context(), tools_for("portfolio"))
    assert result.status == "succeeded"


def test_risk_agent_calls_risk_tool():
    result = RiskAgent().execute({"series_id": "s"}, context(), tools_for("risk"))
    assert result.status == "succeeded"


def test_forecasting_agent_calls_forecast_tool():
    result = ForecastingAgent().execute({"returns": [0.01]}, context(), tools_for("forecasting"))
    assert result.status == "succeeded"


def test_specialist_is_blocked_when_tool_unregistered():
    result = RiskAgent().execute({}, context(), ToolRegistry())
    assert result.status == "blocked"
    assert result.error_code == "TOOL_NOT_REGISTERED"


def test_specialist_preserves_citations():
    citation = {"document_id": "d1", "page_number": 4, "file_hash": "a"*64}
    result = FinancialResearchAgent().execute({"query": "x"}, context(), tools_for("financial_research", lambda p: {"citations": [citation]}))
    assert result.citations == [citation]


def test_specialist_preserves_calculations():
    calc = {"metric": "margin", "value": "0.25", "engine_version": "v1"}
    result = FinancialAnalysisAgent().execute({}, context(), tools_for("financial_analysis", lambda p: {"calculations": [calc]}))
    assert result.calculations == [calc]


def test_specialist_preserves_warnings():
    result = RiskAgent().execute({}, context(), tools_for("risk", lambda p: {"warnings": ["sample warning"]}))
    assert result.warnings == ["sample warning"]


def test_specialist_output_is_structured():
    result = PortfolioAgent().execute({}, context(), tools_for("portfolio", lambda p: {"summary": {"value": "100"}}))
    assert result.output["summary"]["value"] == "100"


def test_each_specialist_has_a_dedicated_tool_name():
    agents = [FinancialResearchAgent(), FinancialAnalysisAgent(), ValuationAgent(), PortfolioAgent(), RiskAgent(), ForecastingAgent()]
    assert len({agent.tool_name for agent in agents}) == 6


def test_specialists_do_not_share_agent_identity():
    agents = [FinancialResearchAgent(), FinancialAnalysisAgent(), ValuationAgent(), PortfolioAgent(), RiskAgent(), ForecastingAgent()]
    assert len({agent.name for agent in agents}) == 6
