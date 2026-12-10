from datetime import datetime, timezone

from finsight.agents.contracts import AgentResult, AgentRunResponse
from finsight.research_reporting.agent_adapter import Part09AgentAdapter


def sample_response():
    now = datetime.now(timezone.utc).isoformat()
    return AgentRunResponse(
        run_id="run-001", request_id="req-001", status="completed", question="Analyse synthetic revenue",
        locale="en-GB", planned_agents=["financial_research"],
        agent_results=[AgentResult(agent_name="financial_research", status="succeeded", output={"summary": "Synthetic facts"},
                                   citations=[{"chunk_id": "chunk-001"}], calculations=[], warnings=[])],
        tool_events=[], report={}, warnings=[], errors=[], started_at=now, finished_at=now,
    )


def test_agent_adapter_consumes_existing_agent_response_without_running_it():
    adapted = Part09AgentAdapter.adapt(sample_response())
    assert adapted["run_id"] == "run-001"
    assert adapted["agent_names"] == ["financial_research"]
    assert adapted["sections"][0].section_id.endswith("financial_research")


def test_agent_adapter_preserves_agent_citations():
    adapted = Part09AgentAdapter.adapt(sample_response())
    assert adapted["citations"][0]["chunk_id"] == "chunk-001"


def test_agent_adapter_uses_existing_reporting_agent_output():
    adapted = Part09AgentAdapter.adapt(sample_response())
    assert adapted["agent_report"]["status"] == "completed"
    assert adapted["agent_report"]["evidence_policy"]["citations_are_preserved"] is True


def test_agent_adapter_accepts_mapping_response():
    adapted = Part09AgentAdapter.adapt(sample_response().model_dump(mode="json"))
    assert adapted["status"] == "completed"


def test_agent_adapter_converts_existing_run_to_report_draft():
    draft = Part09AgentAdapter.to_draft(sample_response(), executive_summary="Pre-supplied summary.")
    assert draft.executive_summary == "Pre-supplied summary."
    assert draft.sections[0].title == "Financial Research"
