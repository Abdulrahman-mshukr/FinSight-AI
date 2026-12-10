import pytest
from pydantic import ValidationError
from finsight.agents.contracts import AgentRunRequest
from finsight.agents.exceptions import AgentConfigurationError
from finsight.agents.planning import plan_agents

@pytest.mark.parametrize("name", ["financial_research", "financial_analysis", "valuation", "portfolio", "risk", "forecasting"])
def test_explicit_specialist_routing(name):
    request = AgentRunRequest(question="run", requested_agents=[name])
    assert plan_agents(request) == [name]

@pytest.mark.parametrize("question,expected", [
    ("Research annual report evidence", "financial_research"),
    ("Analyse financial statements and ratios", "financial_analysis"),
    ("Calculate DCF valuation", "valuation"),
    ("Review portfolio allocation", "portfolio"),
    ("Measure volatility and VaR risk", "risk"),
    ("Forecast returns with backtesting", "forecasting"),
    ("ابحث في التقرير المالي", "financial_research"),
    ("تحليل مالي ونسب الربحية", "financial_analysis"),
    ("احسب تقييم DCF والقيمة العادلة", "valuation"),
    ("تحليل المحفظة وتوزيع الأصول", "portfolio"),
    ("قياس المخاطر والتقلب", "risk"),
    ("توقع العوائد", "forecasting"),
])
def test_keyword_routing_en_ar(question, expected):
    assert expected in plan_agents(AgentRunRequest(question=question))


def test_unknown_question_returns_empty_plan():
    assert plan_agents(AgentRunRequest(question="hello there")) == []


def test_company_question_defaults_to_research():
    assert plan_agents(AgentRunRequest(question="Tell me about this company")) == ["financial_research"]


def test_explicit_task_type_overrides_keywords():
    request = AgentRunRequest(question="portfolio risk", task_type="risk")
    assert plan_agents(request) == ["risk"]


def test_comprehensive_plan_uses_only_provided_agent_inputs():
    request = AgentRunRequest(question="full", task_type="comprehensive", agent_inputs={"valuation": {}, "risk": {}})
    assert plan_agents(request) == ["valuation", "risk"]


def test_unknown_task_type_is_rejected():
    with pytest.raises(AgentConfigurationError):
        plan_agents(AgentRunRequest(question="x", task_type="unsafe"))


def test_orchestrator_converts_unsupported_task_type_to_clarification():
    from finsight.agents.orchestrator import OrchestratorAgent
    selected, warnings = OrchestratorAgent().plan(AgentRunRequest(question="x", task_type="unsafe"))
    assert selected == []
    assert warnings and "clarification" in warnings[0].lower()
