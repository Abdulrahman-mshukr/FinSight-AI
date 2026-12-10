"""FinSight AI Part 12: evidence-grounded research and reporting."""

from .agent_adapter import Part09AgentAdapter
from .artifacts import ReportArtifactWriter
from .claims import ClaimValidator
from .contracts import (
    CalculationReference,
    EvidenceBundle,
    EvidenceReference,
    FinancialFact,
    FinancialFactPack,
    LLMOpsReferences,
    ReportArtifact,
    ReportClaim,
    ReportDraft,
    ReportSection,
    ResearchRequest,
    ResearchScopePolicy,
    ValidatedClaim,
)
from .evaluation_adapter import Part10EvaluationAdapter
from .evidence import EvidenceBuilder
from .facts import FactPackBuilder
from .llmops_adapter import Part11LLMOpsAdapter
from .renderers import render_html, render_json, render_markdown, render_report
from .request_manager import ResearchRequestManager
from .service import ResearchReportingService

__all__ = [
    "CalculationReference", "ClaimValidator", "EvidenceBuilder", "EvidenceBundle", "EvidenceReference",
    "FactPackBuilder", "FinancialFact", "FinancialFactPack", "LLMOpsReferences", "Part09AgentAdapter",
    "Part10EvaluationAdapter", "Part11LLMOpsAdapter", "ReportArtifact", "ReportArtifactWriter",
    "ReportClaim", "ReportDraft", "ReportSection", "ResearchReportingService", "ResearchRequest",
    "ResearchRequestManager", "ResearchScopePolicy", "ValidatedClaim", "render_html", "render_json",
    "render_markdown", "render_report",
]
