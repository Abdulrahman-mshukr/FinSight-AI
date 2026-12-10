"""HTTP request models. Monetary values are represented as decimal strings."""
from typing import Any, Literal
import re
from pydantic import BaseModel, ConfigDict, Field, field_validator


class StrictRequestModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class FinancialAnalyticsRequest(StrictRequestModel):
    records: list[dict[str, Any]] = Field(min_length=1, max_length=10000)


class DCFValuationRequest(StrictRequestModel):
    valuation: dict[str, Any]

    @field_validator("valuation")
    @classmethod
    def require_valuation_object(cls, value: dict[str, Any]) -> dict[str, Any]:
        if not value:
            raise ValueError("valuation must be a non-empty object")
        return value


class PortfolioAnalysisRequest(StrictRequestModel):
    portfolio: dict[str, Any]

    @field_validator("portfolio")
    @classmethod
    def require_portfolio_object(cls, value: dict[str, Any]) -> dict[str, Any]:
        if not value:
            raise ValueError("portfolio must be a non-empty object")
        return value


class RiskAnalysisRequest(StrictRequestModel):
    risk: dict[str, Any]

    @field_validator("risk")
    @classmethod
    def require_risk_object(cls, value: dict[str, Any]) -> dict[str, Any]:
        if not value:
            raise ValueError("risk must be a non-empty object")
        return value


class AgentRunRequest(StrictRequestModel):
    request_id: str = Field(min_length=1, max_length=128)
    question: str = Field(min_length=1, max_length=12000)
    locale: Literal["en-GB", "ar-SA"] = "en-GB"
    task_type: str = Field(min_length=1, max_length=80)
    requested_agents: list[str] = Field(default_factory=list, max_length=6)
    agent_inputs: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)


class RAGRetrieveRequest(StrictRequestModel):
    query: str = Field(min_length=1, max_length=4000)
    metadata_filters: dict[str, Any] = Field(default_factory=dict)


class ReportComposeRequest(StrictRequestModel):
    report_type: str = Field(min_length=1, max_length=100)
    subject: str = Field(min_length=1, max_length=500)
    company_id: str | None = None
    comparison_company_ids: list[str] = Field(default_factory=list, max_length=20)
    periods: list[str] = Field(default_factory=list, max_length=40)
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    locale: Literal["en-GB", "ar-SA"] = "en-GB"
    required_sections: list[str] = Field(default_factory=list, max_length=50)
    evidence_bundle: dict[str, Any]
    fact_pack: dict[str, Any]
    draft: dict[str, Any]
    limitations: list[str] = Field(default_factory=list, max_length=100)


class ReportRenderRequest(StrictRequestModel):
    report: dict[str, Any]
    format: Literal["json", "markdown", "html"]


class ReportExportRequest(StrictRequestModel):
    report: dict[str, Any]
    format: Literal["json", "markdown", "html"]
    filename: str = Field(min_length=1, max_length=120)

    @field_validator("filename")
    @classmethod
    def validate_filename(cls, value: str) -> str:
        if value in {".", ".."} or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,119}", value):
            raise ValueError("filename must be a simple name without directory separators")
        return value
