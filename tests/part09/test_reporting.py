from finsight.agents.contracts import AgentResult
from finsight.agents.reporting import ReportingAgent


def test_reporting_complete_status():
    report = ReportingAgent().compose("question", "en-GB", [AgentResult(agent_name="risk", status="succeeded")], run_id="r")
    assert report["status"] == "completed"


def test_reporting_partial_status():
    results = [AgentResult(agent_name="risk", status="succeeded"), AgentResult(agent_name="portfolio", status="failed", error_code="X")]
    assert ReportingAgent().compose("q", "en-GB", results, run_id="r")["status"] == "partial"


def test_reporting_failed_status():
    results = [AgentResult(agent_name="risk", status="failed", error_code="X")]
    assert ReportingAgent().compose("q", "en-GB", results, run_id="r")["status"] == "failed"


def test_reporting_unknown_route_needs_clarification():
    assert ReportingAgent().compose("q", "en-GB", [], run_id="r")["status"] == "needs_clarification"


def test_reporting_preserves_citations():
    citation = {"page_number": 9, "file_hash": "f"*64}
    result = AgentResult(agent_name="financial_research", status="succeeded", citations=[citation])
    report = ReportingAgent().compose("q", "en-GB", [result], run_id="r")
    assert report["sections"][0]["citations"] == [citation]


def test_reporting_preserves_calculations():
    calculation = {"metric": "fcff", "value": "123"}
    result = AgentResult(agent_name="valuation", status="succeeded", calculations=[calculation])
    report = ReportingAgent().compose("q", "en-GB", [result], run_id="r")
    assert report["sections"][0]["calculations"] == [calculation]


def test_reporting_arabic_message_is_selected():
    report = ReportingAgent().compose("سؤال", "ar-SA", [], run_id="r")
    assert "تعذر" in report["message"]


def test_reporting_discloses_forecast_limitation():
    report = ReportingAgent().compose("forecast", "en-GB", [], run_id="r")
    assert report["evidence_policy"]["forecast_is_not_a_guarantee_or_investment_recommendation"] is True
