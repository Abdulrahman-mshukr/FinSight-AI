"""Local FinSight AI ASGI application entrypoint.

This additive entrypoint assembles the already-tested deterministic API
service registry. It does not connect to a database, load models/providers,
run agents, retrieve RAG evidence, or write report files.
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict

from finsight.api.config import FeatureFlags
from finsight.api.main import create_app
from finsight.application.api_service_wiring import build_api_service_registry
from finsight.research_reporting.contracts import ReportArtifact
from finsight.research_reporting.renderers import render_report as render_research_artifact


class ResearchArtifactRenderRequest(BaseModel):
    """Validated in-memory rendering request for a complete Research ReportArtifact."""

    model_config = ConfigDict(extra="forbid")
    report: ReportArtifact
    format: Literal["json", "markdown", "html"]


_research_render_router = APIRouter(prefix="/api/v1/reports", tags=["research-reports"])


@_research_render_router.post("/research-artifact/render")
def render_research_artifact_route(payload: ResearchArtifactRenderRequest) -> dict[str, str]:
    """Render a full Research ReportArtifact without creating a file."""
    return {
        "report_id": payload.report.report_id,
        "format": payload.format,
        "locale": payload.report.request.locale,
        "content": render_research_artifact(payload.report, payload.format),
    }


def create_local_application():
    """Build a local FastAPI app with deterministic handlers and safe flags."""
    services = build_api_service_registry()
    feature_flags = FeatureFlags()
    application = create_app(services, feature_flags)
    application.include_router(_research_render_router)
    return application


app = create_local_application()