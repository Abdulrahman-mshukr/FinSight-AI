"""Dependency-injection boundary between HTTP routes and FinSight domain services.

No domain service is imported or constructed here. The application can be started
without database, model, embedding-provider, agent, or report-writer activity.
"""
from dataclasses import dataclass
from typing import Any, Callable


Handler = Callable[[dict[str, Any]], Any]


@dataclass
class APIServiceRegistry:
    financial_analytics: Handler | None = None
    dcf_valuation: Handler | None = None
    portfolio_analysis: Handler | None = None
    risk_analysis: Handler | None = None
    agent_run: Handler | None = None
    rag_retrieve: Handler | None = None
    report_compose: Handler | None = None
    report_export: Handler | None = None

    def available(self, name: str) -> bool:
        return callable(getattr(self, name, None))
