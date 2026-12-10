from __future__ import annotations

from typing import Any

from finsight.llmops.contracts import PromptDescriptor

from .contracts import LLMOpsReferences, ReportArtifact


class Part11LLMOpsAdapter:
    """Optional metadata-only adapter to Part 11; no model/provider is loaded or called."""

    @staticmethod
    def references(
        *,
        model_id: str | None = None,
        model_revision: str | None = None,
        prompt_id: str | None = None,
        prompt_version: str | None = None,
        agent_graph_id: str | None = None,
        agent_graph_version: str | None = None,
    ) -> LLMOpsReferences:
        return LLMOpsReferences(
            model_id=model_id,
            model_revision=model_revision,
            prompt_id=prompt_id,
            prompt_version=prompt_version,
            agent_graph_id=agent_graph_id,
            agent_graph_version=agent_graph_version,
        )

    @staticmethod
    def record_metadata_trace(trace_recorder: Any | None, report: ReportArtifact) -> None:
        if trace_recorder is None:
            return
        span_factory = getattr(trace_recorder, "span", None)
        if not callable(span_factory):
            raise TypeError("trace_recorder must expose the Part 11 span() interface")
        tags = {
            "report_id": report.report_id,
            "report_version": report.report_version,
            "report_type": report.request.report_type,
            "locale": report.request.locale,
            "status": report.status,
            "citation_count": len(report.citations),
            "claim_count": len(report.claims),
        }
        with span_factory("research_reporting", "compose_report", tags=tags):
            pass

    @staticmethod
    def verify_prompt(prompt_registry: Any, descriptor: PromptDescriptor | dict[str, Any]) -> bool:
        """Verify a registered prompt file by its Part 11 content hash; no provider is invoked."""
        validated = descriptor if isinstance(descriptor, PromptDescriptor) else PromptDescriptor.model_validate(descriptor)
        verify = getattr(prompt_registry, "verify", None)
        if not callable(verify):
            raise TypeError("prompt_registry must expose the Part 11 verify() interface")
        return bool(verify(validated))
