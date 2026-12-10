from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator

AgentName = Literal[
    "orchestrator", "financial_research", "financial_analysis", "valuation", "portfolio",
    "risk", "forecasting", "reporting",
]
SpecialistName = Literal[
    "financial_research", "financial_analysis", "valuation", "portfolio",
    "risk", "forecasting",
]
RunStatus = Literal["completed", "partial", "failed", "needs_clarification"]
AgentStatus = Literal["succeeded", "partial", "blocked", "failed"]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_assignment=True)


class AgentRunRequest(StrictModel):
    request_id: str = Field(default_factory=lambda: str(uuid4()), min_length=1, max_length=80)
    question: str = Field(min_length=1, max_length=4000)
    locale: Literal["en-GB", "ar-SA"] = "en-GB"
    task_type: str | None = Field(default=None, max_length=60)
    requested_agents: list[SpecialistName] = Field(default_factory=list, max_length=6)
    agent_inputs: dict[str, dict[str, Any]] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("question")
    @classmethod
    def question_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("question must not be blank")
        return value

    @field_validator("requested_agents")
    @classmethod
    def unique_requested_agents(cls, value: list[str]) -> list[str]:
        if len(value) != len(set(value)):
            raise ValueError("requested_agents must not contain duplicates")
        return value

    @field_validator("agent_inputs")
    @classmethod
    def agent_input_names_are_known(cls, value: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
        allowed = {"financial_research", "financial_analysis", "valuation", "portfolio", "risk", "forecasting"}
        unknown = set(value) - allowed
        if unknown:
            raise ValueError(f"agent_inputs contains unknown agents: {', '.join(sorted(unknown))}")
        return value


class AgentTask(StrictModel):
    agent_name: SpecialistName
    payload: dict[str, Any] = Field(default_factory=dict)


class ToolEvent(StrictModel):
    event_id: str = Field(default_factory=lambda: str(uuid4()))
    tool_name: str
    agent_name: str
    permission: Literal["read_only", "compute"]
    status: Literal["succeeded", "failed", "blocked", "timed_out"]
    input_sha256: str
    output_sha256: str | None = None
    elapsed_ms: int = Field(ge=0)
    error_code: str | None = None
    occurred_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class AgentResult(StrictModel):
    agent_name: AgentName
    status: AgentStatus
    output: dict[str, Any] = Field(default_factory=dict)
    citations: list[dict[str, Any]] = Field(default_factory=list)
    calculations: list[dict[str, Any]] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    error_code: str | None = None
    tool_events: list[ToolEvent] = Field(default_factory=list)


class AgentRunResponse(StrictModel):
    run_id: str
    request_id: str
    status: RunStatus
    question: str
    locale: Literal["en-GB", "ar-SA"]
    planned_agents: list[str] = Field(default_factory=list)
    agent_results: list[AgentResult] = Field(default_factory=list)
    tool_events: list[ToolEvent] = Field(default_factory=list)
    report: dict[str, Any] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    started_at: str
    finished_at: str
