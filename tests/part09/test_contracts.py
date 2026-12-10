import pytest
from pydantic import ValidationError
from finsight.agents.contracts import AgentRunRequest, AgentResult, ToolEvent


def test_request_defaults_to_english():
    item = AgentRunRequest(question="Analyse revenue")
    assert item.locale == "en-GB"
    assert item.requested_agents == []


def test_request_accepts_arabic_locale():
    item = AgentRunRequest(question="حلل الإيرادات", locale="ar-SA")
    assert item.locale == "ar-SA"

@pytest.mark.parametrize("value", ["", "   ", "\n\t"])
def test_blank_question_rejected(value):
    with pytest.raises(ValidationError):
        AgentRunRequest(question=value)


def test_unknown_agent_input_rejected():
    with pytest.raises(ValidationError):
        AgentRunRequest(question="test", agent_inputs={"shell": {}})


def test_duplicate_requested_agents_rejected():
    with pytest.raises(ValidationError):
        AgentRunRequest(question="test", requested_agents=["risk", "risk"])


def test_more_than_six_agents_rejected():
    with pytest.raises(ValidationError):
        AgentRunRequest(question="test", requested_agents=["financial_research", "financial_analysis", "valuation", "portfolio", "risk", "forecasting", "risk"])


def test_agent_result_preserves_output_and_status():
    result = AgentResult(agent_name="risk", status="succeeded", output={"var": "0.05"})
    assert result.output["var"] == "0.05"


def test_agent_result_rejects_unknown_status():
    with pytest.raises(ValidationError):
        AgentResult(agent_name="risk", status="unknown")


def test_tool_event_requires_sha256_shape_only_as_string():
    event = ToolEvent(tool_name="x", agent_name="risk", permission="compute", status="succeeded", input_sha256="a"*64, elapsed_ms=1)
    assert len(event.input_sha256) == 64


def test_tool_event_rejects_negative_duration():
    with pytest.raises(ValidationError):
        ToolEvent(tool_name="x", agent_name="risk", permission="compute", status="succeeded", input_sha256="a"*64, elapsed_ms=-1)
