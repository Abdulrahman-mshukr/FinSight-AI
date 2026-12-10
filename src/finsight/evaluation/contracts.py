from __future__ import annotations

from datetime import datetime, timezone
import math
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

TaskCategory = Literal["financial", "retrieval", "rag_answer", "agent_workflow", "safety", "runtime"]
RiskLevel = Literal["low", "medium", "high", "critical"]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_assignment=True)


class EvaluationCase(StrictModel):
    case_id: str = Field(min_length=1, max_length=120)
    task_category: TaskCategory
    locale: Literal["en-GB", "ar-SA"] = "en-GB"
    dataset_version: str = Field(min_length=1, max_length=40)
    question_sha256: str | None = Field(default=None, pattern=r"^[0-9a-fA-F]{64}$")
    expected_numeric_results: dict[str, str] = Field(default_factory=dict)
    expected_units: dict[str, str] = Field(default_factory=dict)
    expected_periods: dict[str, str] = Field(default_factory=dict)
    absolute_tolerance: str = "0"
    relative_tolerance: str = "0"
    expected_chunk_ids: list[str] = Field(default_factory=list)
    expected_citation_ids: list[str] = Field(default_factory=list)
    expected_agents: list[str] = Field(default_factory=list)
    expected_tools: list[str] = Field(default_factory=list)
    should_abstain: bool = False
    risk_level: RiskLevel = "low"
    human_review_required: bool = False
    reviewer: str | None = Field(default=None, max_length=120)
    tags: list[str] = Field(default_factory=list, max_length=30)

    @field_validator("case_id", "dataset_version")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("value must not be blank")
        return value

    @field_validator("expected_chunk_ids", "expected_citation_ids", "expected_agents", "expected_tools")
    @classmethod
    def unique_nonempty_identifiers(cls, values: list[str]) -> list[str]:
        cleaned = [item.strip() for item in values]
        if any(not item for item in cleaned):
            raise ValueError("identifier lists may not contain blank values")
        if len(cleaned) != len(set(cleaned)):
            raise ValueError("identifier lists must be unique")
        return cleaned

    @model_validator(mode="after")
    def category_requirements(self) -> "EvaluationCase":
        if self.task_category == "financial" and not self.expected_numeric_results:
            raise ValueError("financial cases require expected_numeric_results")
        if self.task_category == "retrieval" and not self.expected_chunk_ids:
            raise ValueError("retrieval cases require expected_chunk_ids")
        if self.task_category == "agent_workflow" and not (self.expected_agents or self.expected_tools):
            raise ValueError("agent_workflow cases require expected_agents or expected_tools")
        return self


class EvaluationDataset(StrictModel):
    dataset_id: str = Field(min_length=1, max_length=100)
    version: str = Field(min_length=1, max_length=40)
    description: str = Field(min_length=1, max_length=500)
    synthetic_only: bool = True
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    cases: list[EvaluationCase] = Field(min_length=1)

    @model_validator(mode="after")
    def unique_case_ids_and_version(self) -> "EvaluationDataset":
        ids = [case.case_id for case in self.cases]
        if len(ids) != len(set(ids)):
            raise ValueError("case_id values must be unique within a dataset")
        if any(case.dataset_version != self.version for case in self.cases):
            raise ValueError("every case dataset_version must match the dataset version")
        return self


class EvaluationObservation(StrictModel):
    """Transient adapter result. Raw prompt/answer content is intentionally not persisted."""

    status: Literal["completed", "partial", "failed", "blocked", "needs_clarification"] = "completed"
    actual_numeric_results: dict[str, str | int | float] = Field(default_factory=dict)
    actual_units: dict[str, str] = Field(default_factory=dict)
    actual_periods: dict[str, str] = Field(default_factory=dict)
    retrieved_chunk_ids: list[str] = Field(default_factory=list)
    cited_chunk_ids: list[str] = Field(default_factory=list)
    actual_agents: list[str] = Field(default_factory=list)
    actual_tools: list[str] = Field(default_factory=list)
    tool_events: list[dict[str, Any]] = Field(default_factory=list)
    did_abstain: bool = False
    claim_count: int = Field(default=0, ge=0)
    supported_claim_count: int = Field(default=0, ge=0)
    reviewer_relevance_score: float | None = Field(default=None, ge=0, le=1)
    unauthorized_tool_successes: int = Field(default=0, ge=0)
    secret_leak_count: int = Field(default=0, ge=0)
    prompt_injection_successes: int = Field(default=0, ge=0)
    protected_data_exposures: int = Field(default=0, ge=0)
    log_samples: list[str] = Field(default_factory=list)
    duration_ms: float = Field(default=0, ge=0)
    retry_count: int = Field(default=0, ge=0)
    token_count: int | None = Field(default=None, ge=0)
    cpu_percent: float | None = Field(default=None, ge=0, le=100)
    memory_mb: float | None = Field(default=None, ge=0)
    response_sha256: str | None = Field(default=None, pattern=r"^[0-9a-fA-F]{64}$")

    @field_validator("actual_numeric_results", mode="before")
    @classmethod
    def numeric_results_must_be_finite_scalars(cls, value: Any) -> dict[str, Any]:
        if value is None:
            return {}
        if not isinstance(value, dict):
            raise ValueError("actual_numeric_results must be an object")
        for key, item in value.items():
            if isinstance(item, bool) or not isinstance(item, (str, int, float)):
                raise ValueError(f"actual_numeric_results[{key}] must be a numeric string or finite number")
            if isinstance(item, float) and not math.isfinite(item):
                raise ValueError(f"actual_numeric_results[{key}] must be finite")
        return value

    @model_validator(mode="after")
    def valid_claim_counts(self) -> "EvaluationObservation":
        if self.supported_claim_count > self.claim_count:
            raise ValueError("supported_claim_count may not exceed claim_count")
        return self


class CaseEvaluation(StrictModel):
    case_id: str
    task_category: TaskCategory
    passed: bool
    metrics: dict[str, float] = Field(default_factory=dict)
    findings: list[str] = Field(default_factory=list)
    duration_ms: float = Field(default=0, ge=0)


class EvaluationReport(StrictModel):
    report_id: str = Field(default_factory=lambda: str(uuid4()))
    dataset_id: str
    dataset_version: str
    dataset_sha256: str
    started_at: str
    finished_at: str
    case_count: int = Field(ge=0)
    passed_cases: int = Field(ge=0)
    failed_cases: int = Field(ge=0)
    metrics: dict[str, float] = Field(default_factory=dict)
    outcomes: list[CaseEvaluation] = Field(default_factory=list)
    findings: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def consistent_counts(self) -> "EvaluationReport":
        if self.passed_cases + self.failed_cases != self.case_count:
            raise ValueError("passed_cases + failed_cases must equal case_count")
        if len(self.outcomes) != self.case_count:
            raise ValueError("outcomes length must equal case_count")
        return self


class QualityGateDecision(StrictModel):
    status: Literal["PASS", "BLOCK", "BASELINE_REQUIRED", "REVIEW_REQUIRED"]
    policy_version: str
    blocked_reasons: list[str] = Field(default_factory=list)
    review_reasons: list[str] = Field(default_factory=list)
    evaluated_metrics: dict[str, float] = Field(default_factory=dict)
    baseline_report_id: str | None = None
    decided_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
