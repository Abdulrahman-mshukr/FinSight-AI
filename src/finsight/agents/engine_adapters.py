from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from .exceptions import AgentConfigurationError
from .policies import ToolPermission
from .tool_registry import ToolDefinition, ToolPayload, ToolRegistry


class ForecastToolPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    payload: dict[str, Any] = Field(default_factory=dict)


def register_engine_tools(registry: ToolRegistry, *, rag_service: Any | None = None) -> ToolRegistry:
    """Register only Part 03-08 domain engines; no database or external services are opened."""

    def analyse_financials(payload: dict[str, Any]) -> dict[str, Any]:
        from finsight.analytics.engine import FinancialAnalyticsEngine
        records = payload.get("records")
        if not isinstance(records, list) or not records:
            raise ValueError("records must be a non-empty list of accepted financial facts")
        reports = FinancialAnalyticsEngine().analyze(records)
        return {"engine_version": "financial-analytics-v1.0.0", "reports": [item.to_dict() for item in reports]}

    def calculate_dcf(payload: dict[str, Any]) -> dict[str, Any]:
        from finsight.valuation.engine import DCFValuationEngine
        from finsight.valuation.models import DCFValuationRequest
        request = DCFValuationRequest.from_mapping(payload)
        return DCFValuationEngine().calculate(request)

    def analyse_portfolio(payload: dict[str, Any]) -> dict[str, Any]:
        from finsight.portfolio.engine import PortfolioAnalyticsEngine
        from finsight.portfolio.models import PortfolioRequest
        request = PortfolioRequest.from_mapping(payload)
        return PortfolioAnalyticsEngine().analyze(request)

    def calculate_risk(payload: dict[str, Any]) -> dict[str, Any]:
        from finsight.risk.engine import analyze
        from finsight.risk.models import RiskAnalysisRequest
        request = RiskAnalysisRequest.from_dict(payload)
        return analyze(request)

    def run_forecast(payload: dict[str, Any]) -> dict[str, Any]:
        import numpy as np
        from finsight.risk.backtesting import forecast_returns, walk_forward_backtest
        returns = payload.get("returns")
        horizon = payload.get("horizon")
        backtest_fraction = payload.get("backtest_fraction", 0.2)
        if not isinstance(returns, list) or len(returns) < 10:
            raise ValueError("returns must contain at least ten supplied observations")
        if isinstance(horizon, bool) or not isinstance(horizon, int) or not 1 <= horizon <= 60:
            raise ValueError("horizon must be an integer between 1 and 60")
        if isinstance(backtest_fraction, bool) or not isinstance(backtest_fraction, (int, float)) or not 0.05 <= float(backtest_fraction) <= 0.5:
            raise ValueError("backtest_fraction must be between 0.05 and 0.5")
        values = np.asarray(returns, dtype=np.float64)
        if not np.isfinite(values).all():
            raise ValueError("returns must all be finite")
        backtest = walk_forward_backtest(values, float(backtest_fraction))
        method = payload.get("method") or backtest.get("selected_method")
        if method not in {"ZERO_RETURN", "HISTORICAL_MEAN", "LINEAR_AR"}:
            raise ValueError("method must be a supported method or omitted for backtest selection")
        forecast = forecast_returns(values, horizon, method)
        return {
            "status": "completed", "method": method, "horizon": horizon,
            "forecast_returns": forecast, "backtest": backtest,
            "is_forecast": True,
            "disclaimer": "Forecasts are estimates from supplied observations, not guarantees or investment recommendations.",
        }

    registry.register(ToolDefinition(
        name="analyze_financials", description="Analyse supplied accepted Part 03 financial facts using Part 04.",
        handler=analyse_financials, permission=ToolPermission.COMPUTE,
        allowed_agents=frozenset({"financial_analysis"}), timeout_seconds=30,
    ))
    registry.register(ToolDefinition(
        name="calculate_dcf", description="Calculate a validated DCF request using Part 05 and explicit assumptions.",
        handler=calculate_dcf, permission=ToolPermission.COMPUTE,
        allowed_agents=frozenset({"valuation"}), timeout_seconds=30,
    ))
    registry.register(ToolDefinition(
        name="analyze_portfolio", description="Analyse supplied portfolio positions and transactions using Part 06.",
        handler=analyse_portfolio, permission=ToolPermission.COMPUTE,
        allowed_agents=frozenset({"portfolio"}), timeout_seconds=30,
    ))
    registry.register(ToolDefinition(
        name="calculate_risk_metrics", description="Calculate risk statistics from a validated supplied series using Part 07.",
        handler=calculate_risk, permission=ToolPermission.COMPUTE,
        allowed_agents=frozenset({"risk"}), timeout_seconds=30,
    ))
    registry.register(ToolDefinition(
        name="run_forecast", description="Walk-forward backtest and forecast supplied returns using Part 07.",
        handler=run_forecast, permission=ToolPermission.COMPUTE,
        allowed_agents=frozenset({"forecasting"}), timeout_seconds=30,
    ))

    if rag_service is not None:
        def search_documents(payload: dict[str, Any]) -> dict[str, Any]:
            query = payload.get("query")
            if not isinstance(query, str) or not query.strip():
                raise ValueError("query is required")
            metadata_filters = payload.get("metadata_filters")
            ranked = rag_service.retrieve(query, metadata_filters=metadata_filters)
            evidence = []
            for item in ranked:
                chunk = item.chunk
                document = rag_service._documents.get(chunk.document_id)
                evidence.append({
                    "document_id": chunk.document_id,
                    "document_title": document.title if document else chunk.document_id,
                    "issuer": chunk.issuer,
                    "period": chunk.fiscal_period or (str(chunk.fiscal_year) if chunk.fiscal_year else None),
                    "page_number": chunk.page_number,
                    "section": chunk.section,
                    "chunk_id": chunk.chunk_id,
                    "source_url": document.source_url if document else None,
                    "file_hash": chunk.source_file_hash,
                    "quoted_span": chunk.content[:1200],
                    "score": float(item.score),
                    "is_synthetic": chunk.is_synthetic,
                })
            return {"status": "completed" if evidence else "no_evidence", "query": query, "citations": evidence,
                    "evidence_count": len(evidence), "abstained": not bool(evidence)}

        registry.register(ToolDefinition(
            name="search_documents", description="Retrieve approved local Financial RAG evidence and page-level citations.",
            handler=search_documents, permission=ToolPermission.READ_ONLY,
            allowed_agents=frozenset({"financial_research"}), timeout_seconds=30,
        ))
    return registry


def build_default_tool_registry(*, rag_service: Any | None = None, policy=None) -> ToolRegistry:
    from .policies import DEFAULT_POLICY
    registry = ToolRegistry(policy or DEFAULT_POLICY)
    return register_engine_tools(registry, rag_service=rag_service)
