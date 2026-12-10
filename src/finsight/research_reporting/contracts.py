from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


ReportType = Literal[
    "company_research",
    "financial_performance",
    "financial_statement_analysis",
    "valuation_dcf",
    "portfolio_analysis",
    "risk_assessment",
    "forecasting",
    "comparative_financial",
    "executive_brief",
]
Locale = Literal["en-GB", "ar-SA"]
ReportStatus = Literal["completed", "partial", "blocked"]
ClaimType = Literal["disclosed_fact", "calculated_result", "interpretation", "assumption", "forecast"]
SupportStatus = Literal["supported", "unsupported", "review_required"]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_assignment=True)


class ResearchRequest(StrictModel):
    request_id: str = Field(default_factory=lambda: str(uuid4()), min_length=1, max_length=80)
    report_type: ReportType
    subject: str = Field(min_length=1, max_length=200)
    company_id: str | None = Field(default=None, min_length=1, max_length=100)
    comparison_company_ids: list[str] = Field(default_factory=list, max_length=20)
    period_start: date | None = None
    period_end: date | None = None
    currency: str | None = Field(default=None, pattern=r"^[A-Z]{3}$")
    locale: Locale = "en-GB"
    required_sections: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("subject")
    @classmethod
    def clean_subject(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("subject must not be blank")
        if any(char in value for char in "*?[]"):
            raise ValueError("wildcard subjects are not permitted")
        return value

    @field_validator("company_id")
    @classmethod
    def clean_company_id(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value or any(char in value for char in "*?[]"):
            raise ValueError("company_id must be a concrete identifier")
        return value

    @field_validator("comparison_company_ids")
    @classmethod
    def unique_comparison_companies(cls, values: list[str]) -> list[str]:
        cleaned = [item.strip() for item in values]
        if any(not item or any(char in item for char in "*?[]") for item in cleaned):
            raise ValueError("comparison_company_ids must contain concrete non-blank identifiers")
        if len(cleaned) != len(set(cleaned)):
            raise ValueError("comparison_company_ids must be unique")
        return cleaned

    @field_validator("required_sections")
    @classmethod
    def unique_sections(cls, values: list[str]) -> list[str]:
        cleaned = [item.strip() for item in values]
        if any(not item for item in cleaned) or len(cleaned) != len(set(cleaned)):
            raise ValueError("required_sections must contain unique non-blank names")
        return cleaned

    @model_validator(mode="after")
    def validate_period(self) -> "ResearchRequest":
        if self.period_start and self.period_end and self.period_end < self.period_start:
            raise ValueError("period_end must not precede period_start")
        if self.report_type in {"company_research", "financial_performance", "financial_statement_analysis", "valuation_dcf"} and not self.company_id:
            raise ValueError("this report type requires an explicit company_id")
        if self.report_type == "comparative_financial" and len(self.comparison_company_ids) < 2:
            raise ValueError("comparative_financial requires at least two explicit comparison_company_ids")
        if self.report_type != "comparative_financial" and self.comparison_company_ids:
            raise ValueError("comparison_company_ids are only valid for comparative_financial reports")
        return self


class ResearchScopePolicy(StrictModel):
    policy_version: str = Field(default="1.0.0", min_length=1, max_length=40)
    approved_company_ids: list[str] = Field(default_factory=list, max_length=200)
    approved_source_ids: list[str] = Field(default_factory=list, max_length=50)
    allow_synthetic_test_data: bool = False
    max_evidence_items: int = Field(default=40, ge=1, le=200)

    @field_validator("approved_company_ids", "approved_source_ids")
    @classmethod
    def unique_allowlist(cls, values: list[str]) -> list[str]:
        cleaned = [item.strip() for item in values]
        if any(not item for item in cleaned) or len(cleaned) != len(set(cleaned)):
            raise ValueError("allowlists must contain unique non-blank identifiers")
        if any(any(char in item for char in "*?[]") for item in cleaned):
            raise ValueError("wildcards are not permitted in allowlists")
        return cleaned


class EvidenceReference(StrictModel):
    evidence_id: str = Field(min_length=1, max_length=160)
    source_id: str = Field(min_length=1, max_length=100)
    company_id: str | None = Field(default=None, min_length=1, max_length=100)
    document_id: str = Field(min_length=1, max_length=160)
    document_title: str = Field(min_length=1, max_length=300)
    file_sha256: str = Field(pattern=r"^[0-9a-fA-F]{64}$")
    page_number: int = Field(ge=1)
    section: str | None = Field(default=None, max_length=200)
    issuer: str | None = Field(default=None, max_length=300)
    period: str | None = Field(default=None, max_length=80)
    currency: str | None = Field(default=None, pattern=r"^[A-Z]{3}$")
    unit: str | None = Field(default=None, max_length=80)
    quoted_span: str = Field(min_length=1, max_length=1200)
    retrieval_score: float = Field(default=0.0, ge=0)
    is_synthetic: bool = True


class EvidenceBundle(StrictModel):
    query: str = Field(min_length=1, max_length=4000)
    evidence: list[EvidenceReference] = Field(default_factory=list, max_length=200)
    excluded_injection_ids: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def unique_evidence(self) -> "EvidenceBundle":
        identifiers = [item.evidence_id for item in self.evidence]
        if len(identifiers) != len(set(identifiers)):
            raise ValueError("evidence identifiers must be unique")
        return self


class CalculationReference(StrictModel):
    calculation_id: str = Field(min_length=1, max_length=160)
    engine_name: str = Field(min_length=1, max_length=100)
    company_id: str | None = Field(default=None, min_length=1, max_length=100)
    engine_version: str | None = Field(default=None, max_length=80)
    method: str = Field(min_length=1, max_length=160)
    result_sha256: str = Field(pattern=r"^[0-9a-fA-F]{64}$")
    input_fact_ids: list[str] = Field(default_factory=list, max_length=100)
    period: str | None = Field(default=None, max_length=80)
    currency: str | None = Field(default=None, pattern=r"^[A-Z]{3}$")
    unit: str | None = Field(default=None, max_length=80)

    @field_validator("input_fact_ids")
    @classmethod
    def unique_input_facts(cls, values: list[str]) -> list[str]:
        if len(values) != len(set(values)) or any(not item.strip() for item in values):
            raise ValueError("input_fact_ids must be unique and non-blank")
        return values


class FinancialFact(StrictModel):
    fact_id: str = Field(min_length=1, max_length=160)
    metric_name: str = Field(min_length=1, max_length=160)
    company_id: str | None = Field(default=None, min_length=1, max_length=100)
    value: Decimal
    currency: str | None = Field(default=None, pattern=r"^[A-Z]{3}$")
    unit: str = Field(default="", max_length=80)
    period: str = Field(min_length=1, max_length=80)
    evidence_ids: list[str] = Field(default_factory=list, max_length=100)
    calculation_id: str | None = Field(default=None, max_length=160)
    description: str = Field(default="", max_length=500)

    @field_validator("value", mode="before")
    @classmethod
    def exact_finite_decimal(cls, value: Any) -> Decimal:
        if isinstance(value, bool) or isinstance(value, float):
            raise ValueError("financial fact values must be exact decimal strings, integers or Decimal values")
        try:
            parsed = value if isinstance(value, Decimal) else Decimal(str(value))
        except (InvalidOperation, ValueError, TypeError) as exc:
            raise ValueError("financial fact value is not a valid decimal") from exc
        if not parsed.is_finite():
            raise ValueError("financial fact value must be finite")
        return parsed

    @field_validator("evidence_ids")
    @classmethod
    def unique_evidence_ids(cls, values: list[str]) -> list[str]:
        if len(values) != len(set(values)) or any(not item.strip() for item in values):
            raise ValueError("evidence_ids must be unique and non-blank")
        return values

    @model_validator(mode="after")
    def require_provenance(self) -> "FinancialFact":
        if not self.evidence_ids and not self.calculation_id:
            raise ValueError("a financial fact requires evidence_ids or a calculation_id")
        return self


class FinancialFactPack(StrictModel):
    facts: list[FinancialFact] = Field(default_factory=list, max_length=500)
    calculations: list[CalculationReference] = Field(default_factory=list, max_length=200)

    @model_validator(mode="after")
    def unique_ids(self) -> "FinancialFactPack":
        fact_ids = [item.fact_id for item in self.facts]
        calc_ids = [item.calculation_id for item in self.calculations]
        if len(fact_ids) != len(set(fact_ids)):
            raise ValueError("fact_id values must be unique")
        if len(calc_ids) != len(set(calc_ids)):
            raise ValueError("calculation_id values must be unique")
        return self


class ReportClaim(StrictModel):
    claim_id: str = Field(min_length=1, max_length=160)
    text: str = Field(min_length=1, max_length=3000)
    claim_type: ClaimType
    evidence_ids: list[str] = Field(default_factory=list, max_length=100)
    calculation_ids: list[str] = Field(default_factory=list, max_length=100)
    assumption_basis: str | None = Field(default=None, max_length=1000)
    material: bool = True

    @field_validator("text")
    @classmethod
    def claim_text_nonblank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("claim text must not be blank")
        return value

    @field_validator("evidence_ids", "calculation_ids")
    @classmethod
    def unique_references(cls, values: list[str]) -> list[str]:
        if len(values) != len(set(values)) or any(not item.strip() for item in values):
            raise ValueError("claim references must be unique and non-blank")
        return values


class ValidatedClaim(StrictModel):
    claim: ReportClaim
    support_status: SupportStatus
    support_reasons: list[str] = Field(default_factory=list)


class ReportSection(StrictModel):
    section_id: str = Field(min_length=1, max_length=120)
    title: str = Field(min_length=1, max_length=240)
    body: str = Field(default="", max_length=30000)
    claim_ids: list[str] = Field(default_factory=list, max_length=200)

    @field_validator("claim_ids")
    @classmethod
    def unique_claim_ids(cls, values: list[str]) -> list[str]:
        if len(values) != len(set(values)) or any(not item.strip() for item in values):
            raise ValueError("claim_ids must be unique and non-blank")
        return values


class ReportDraft(StrictModel):
    executive_summary: str = Field(default="", max_length=10000)
    executive_summary_claim_ids: list[str] = Field(default_factory=list, max_length=200)
    sections: list[ReportSection] = Field(default_factory=list, max_length=30)
    claims: list[ReportClaim] = Field(default_factory=list, max_length=500)
    limitations: list[str] = Field(default_factory=list, max_length=100)
    warnings: list[str] = Field(default_factory=list, max_length=100)

    @model_validator(mode="after")
    def unique_section_and_claim_ids(self) -> "ReportDraft":
        section_ids = [item.section_id for item in self.sections]
        claim_ids = [item.claim_id for item in self.claims]
        if len(section_ids) != len(set(section_ids)):
            raise ValueError("section_id values must be unique")
        if len(claim_ids) != len(set(claim_ids)):
            raise ValueError("claim_id values must be unique")
        known_claims = set(claim_ids)
        linked_claims = set(self.executive_summary_claim_ids)
        linked_claims.update(claim_id for section in self.sections for claim_id in section.claim_ids)
        unknown = linked_claims - known_claims
        if unknown:
            raise ValueError("report narrative references unknown claim identifiers")
        if len(self.executive_summary_claim_ids) != len(set(self.executive_summary_claim_ids)):
            raise ValueError("executive_summary_claim_ids must be unique")
        return self


class LLMOpsReferences(StrictModel):
    model_id: str | None = Field(default=None, max_length=120)
    model_revision: str | None = Field(default=None, max_length=120)
    prompt_id: str | None = Field(default=None, max_length=120)
    prompt_version: str | None = Field(default=None, pattern=r"^v[1-9][0-9]*$")
    agent_graph_id: str | None = Field(default=None, max_length=120)
    agent_graph_version: str | None = Field(default=None, max_length=80)


class ReportArtifact(StrictModel):
    schema_version: int = 1
    report_id: str = Field(default_factory=lambda: str(uuid4()))
    report_version: str = "1.0.0"
    request: ResearchRequest
    status: ReportStatus
    title: str = Field(min_length=1, max_length=300)
    executive_summary: str = Field(default="", max_length=10000)
    executive_summary_claim_ids: list[str] = Field(default_factory=list, max_length=200)
    sections: list[ReportSection] = Field(default_factory=list)
    facts: list[FinancialFact] = Field(default_factory=list)
    claims: list[ValidatedClaim] = Field(default_factory=list)
    citations: list[EvidenceReference] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    agent_names: list[str] = Field(default_factory=list)
    llmops: LLMOpsReferences = Field(default_factory=LLMOpsReferences)
    evaluation_status: Literal["not_evaluated", "pass", "block", "review_required", "baseline_required"] = "not_evaluated"
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    @model_validator(mode="after")
    def validate_report_references(self) -> "ReportArtifact":
        evidence_ids = [item.evidence_id for item in self.citations]
        if len(evidence_ids) != len(set(evidence_ids)):
            raise ValueError("report citations must be unique")
        fact_ids = [item.fact_id for item in self.facts]
        if len(fact_ids) != len(set(fact_ids)):
            raise ValueError("report facts must be unique")
        claim_ids = [item.claim.claim_id for item in self.claims]
        if len(claim_ids) != len(set(claim_ids)):
            raise ValueError("report claims must be unique")
        linked_claims = set(self.executive_summary_claim_ids)
        linked_claims.update(identifier for section in self.sections for identifier in section.claim_ids)
        if linked_claims - set(claim_ids):
            raise ValueError("report narrative references unknown claim identifiers")
        if len(self.executive_summary_claim_ids) != len(set(self.executive_summary_claim_ids)):
            raise ValueError("executive_summary_claim_ids must be unique")
        return self
