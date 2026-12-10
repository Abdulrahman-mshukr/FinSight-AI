"""Explicit, local-only wiring from the Part 13 HTTP API to domain services.

This module deliberately does not construct or connect to databases, Docker,
model providers, agents, or RAG services. Sensitive capabilities remain
unbound and disabled. All domain inputs are supplied explicitly by the caller.
"""

from __future__ import annotations

from datetime import date
from typing import Any, Callable, Mapping


def _raise_domain_input_problem(exc: Exception) -> None:
    """Raise a safe 422 API problem without echoing user-submitted values."""
    from finsight.api.errors import ApiProblem

    raise ApiProblem(
        422,
        "DOMAIN_INPUT_INVALID",
        "The supplied input did not satisfy the financial domain contract.",
    ) from exc


def _period_mapping(periods: Any) -> tuple[dict[str, date], list[str]]:
    """Map only explicit ISO dates; never infer a fiscal calendar from labels."""
    if periods in (None, []):
        return {}, []
    if not isinstance(periods, list) or len(periods) not in (1, 2):
        return {}, [
            "API period labels were preserved as a limitation because the domain reporting contract accepts only an optional ISO date range."
        ]

    parsed: list[date] = []
    for item in periods:
        if not isinstance(item, str):
            return {}, [
                "API period labels were not translated because they were not ISO YYYY-MM-DD dates. No fiscal calendar was assumed."
            ]
        try:
            value = date.fromisoformat(item)
        except ValueError:
            return {}, [
                "API period labels were not translated because they were not ISO YYYY-MM-DD dates. No fiscal calendar was assumed."
            ]
        if value.isoformat() != item:
            return {}, [
                "API period labels were not translated because they were not canonical ISO YYYY-MM-DD dates."
            ]
        parsed.append(value)

    if len(parsed) == 1:
        return {"period_end": parsed[0]}, []
    return {"period_start": parsed[0], "period_end": parsed[1]}, []


def _analytics_handler(engine: Any) -> Callable[[dict[str, Any]], list[dict[str, Any]]]:
    def handle(payload: dict[str, Any]) -> list[dict[str, Any]]:
        try:
            reports = engine.analyze(payload["records"])
            output: list[dict[str, Any]] = []
            for report in reports:
                to_dict = getattr(report, "to_dict", None)
                if callable(to_dict):
                    output.append(to_dict())
                elif isinstance(report, Mapping):
                    output.append(dict(report))
                else:
                    raise TypeError("analytics engine returned an unsupported report value")
            return output
        except (ValueError, TypeError) as exc:
            _raise_domain_input_problem(exc)

    return handle


def _dcf_handler(engine: Any, request_factory: Callable[[Any], Any]) -> Callable[[dict[str, Any]], Any]:
    def handle(payload: dict[str, Any]) -> Any:
        try:
            validated_request = request_factory(payload)
            return engine.calculate(validated_request)
        except (ValueError, TypeError) as exc:
            _raise_domain_input_problem(exc)

    return handle


def _portfolio_handler(engine: Any, request_factory: Callable[[Any], Any]) -> Callable[[dict[str, Any]], Any]:
    def handle(payload: dict[str, Any]) -> Any:
        try:
            validated_request = request_factory(payload)
            return engine.analyze(validated_request)
        except (ValueError, TypeError) as exc:
            _raise_domain_input_problem(exc)

    return handle


def _risk_handler(analyser: Callable[[Any], Any], request_factory: Callable[[Any], Any]) -> Callable[[dict[str, Any]], Any]:
    def handle(payload: dict[str, Any]) -> Any:
        try:
            validated_request = request_factory(payload)
            return analyser(validated_request)
        except (ValueError, TypeError) as exc:
            _raise_domain_input_problem(exc)

    return handle


def _report_compose_handler(reporting_service: Any) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def handle(payload: dict[str, Any]) -> dict[str, Any]:
        try:
            from finsight.research_reporting.contracts import (
                EvidenceBundle,
                FinancialFactPack,
                ReportDraft,
            )

            period_fields, period_limitations = _period_mapping(payload.get("periods", []))
            request: dict[str, Any] = {
                "report_type": payload["report_type"],
                "subject": payload["subject"],
                "company_id": payload.get("company_id"),
                "comparison_company_ids": list(payload.get("comparison_company_ids") or []),
                "currency": payload.get("currency"),
                "locale": payload.get("locale", "en-GB"),
                "required_sections": list(payload.get("required_sections") or []),
            }
            request.update(period_fields)

            evidence = EvidenceBundle.model_validate(payload["evidence_bundle"])
            fact_pack = FinancialFactPack.model_validate(payload["fact_pack"])
            draft = ReportDraft.model_validate(payload["draft"])
            limitations = list(payload.get("limitations") or []) + period_limitations

            # Explicit inputs only: this handler does not call retrieve_evidence,
            # any RAG service, an agent, an LLM, or a report file writer.
            artifact = reporting_service.create_report(
                request=request,
                draft=draft,
                evidence=evidence,
                fact_pack=fact_pack,
                additional_limitations=limitations,
            )
            return artifact.model_dump(mode="json")
        except (ValueError, TypeError) as exc:
            _raise_domain_input_problem(exc)

    return handle


def build_api_service_registry(
    *,
    analytics_engine: Any | None = None,
    dcf_engine: Any | None = None,
    portfolio_engine: Any | None = None,
    risk_analyser: Callable[[Any], Any] | None = None,
    reporting_service: Any | None = None,
) -> Any:
    """Create the safe API registry using already-installed local domain code.

    Optional engine arguments are dependency-injection seams for isolated tests.
    The defaults instantiate deterministic calculation services only. No
    database, network, provider, model, RAG, or agent connection is created.
    """
    from finsight.analytics.engine import FinancialAnalyticsEngine
    from finsight.api.service_registry import APIServiceRegistry
    from finsight.portfolio.engine import PortfolioAnalyticsEngine
    from finsight.portfolio.models import PortfolioRequest
    from finsight.risk.engine import analyze as default_risk_analyser
    from finsight.risk.models import RiskAnalysisRequest
    from finsight.research_reporting.contracts import ResearchScopePolicy
    from finsight.research_reporting.service import ResearchReportingService
    from finsight.valuation.engine import DCFValuationEngine
    from finsight.valuation.models import DCFValuationRequest

    resolved_analytics_engine = analytics_engine if analytics_engine is not None else FinancialAnalyticsEngine()
    resolved_dcf_engine = dcf_engine if dcf_engine is not None else DCFValuationEngine()
    resolved_portfolio_engine = portfolio_engine if portfolio_engine is not None else PortfolioAnalyticsEngine()
    resolved_risk_analyser = risk_analyser if risk_analyser is not None else default_risk_analyser
    resolved_reporting_service = (
        reporting_service if reporting_service is not None else ResearchReportingService(ResearchScopePolicy())
    )

    return APIServiceRegistry(
        financial_analytics=_analytics_handler(resolved_analytics_engine),
        dcf_valuation=_dcf_handler(resolved_dcf_engine, DCFValuationRequest.from_mapping),
        portfolio_analysis=_portfolio_handler(resolved_portfolio_engine, PortfolioRequest.from_mapping),
        risk_analysis=_risk_handler(resolved_risk_analyser, RiskAnalysisRequest.from_dict),
        report_compose=_report_compose_handler(resolved_reporting_service),
        # Sensitive capabilities intentionally remain unbound.
        agent_run=None,
        rag_retrieve=None,
        report_export=None,
    )


def create_local_api_app() -> Any:
    """Create the local FastAPI app with safe domain adapters explicitly wired."""
    from finsight.api.config import FeatureFlags
    from finsight.api.main import create_app

    return create_app(
        services=build_api_service_registry(),
        feature_flags=FeatureFlags(
            agent_runs_enabled=False,
            rag_retrieval_enabled=False,
            report_export_enabled=False,
        ),
    )


__all__ = ["build_api_service_registry", "create_local_api_app"]
