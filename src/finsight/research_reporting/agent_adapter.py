from __future__ import annotations

from typing import Any

from finsight.agents.contracts import AgentRunResponse
from finsight.agents.reporting import ReportingAgent

from .contracts import ReportDraft, ReportSection


class Part09AgentAdapter:
    """Consumes an existing Part 09 result; it never starts an agent run or tool call."""

    @staticmethod
    def adapt(response: AgentRunResponse | dict[str, Any]) -> dict[str, Any]:
        run = response if isinstance(response, AgentRunResponse) else AgentRunResponse.model_validate(response)
        report = ReportingAgent().compose(
            run.question, run.locale, run.agent_results,
            run_id=run.run_id, warnings=run.warnings,
        )
        sections: list[ReportSection] = []
        for index, result in enumerate(run.agent_results, start=1):
            output_text = str(result.output) if not result.output else __import__("json").dumps(
                result.output, ensure_ascii=False, sort_keys=True, default=str,
            )
            body = output_text
            if result.warnings:
                body += "\n\nWarnings: " + "; ".join(result.warnings)
            sections.append(ReportSection(
                section_id=f"agent-{index}-{result.agent_name}",
                title=result.agent_name.replace("_", " ").title(),
                body=body,
                claim_ids=[],
            ))
        return {
            "run_id": run.run_id,
            "request_id": run.request_id,
            "status": run.status,
            "locale": run.locale,
            "planned_agents": list(run.planned_agents),
            "agent_names": [item.agent_name for item in run.agent_results],
            "agent_report": report,
            "sections": sections,
            "citations": [citation for result in run.agent_results for citation in result.citations],
            "calculations": [calculation for result in run.agent_results for calculation in result.calculations],
            "warnings": list(run.warnings) + [warning for result in run.agent_results for warning in result.warnings],
        }

    @staticmethod
    def to_draft(response: AgentRunResponse | dict[str, Any], *, executive_summary: str = "") -> ReportDraft:
        adapted = Part09AgentAdapter.adapt(response)
        return ReportDraft(
            executive_summary=executive_summary,
            sections=adapted["sections"],
            claims=[],
            warnings=adapted["warnings"],
        )
