from fastapi import APIRouter, Request
from ..errors import ApiProblem
from ..models import ReportComposeRequest, ReportRenderRequest, ReportExportRequest
from ..serialisation import render_report
from .common import envelope, invoke_handler, require_handler

router = APIRouter()


@router.post("/reports/compose")
async def compose_report(payload: ReportComposeRequest, request: Request):
    handler = require_handler(request, "report_compose")
    # Composition receives explicit evidence/fact-pack/draft inputs. It must not
    # trigger hidden RAG retrieval or agent inference.
    result = await invoke_handler(handler, payload.model_dump(mode="json"))
    return envelope(request, result)


@router.post("/reports/render")
async def render_report_endpoint(payload: ReportRenderRequest, request: Request):
    try:
        rendered = render_report(payload.report, payload.format)
    except ValueError:
        raise ApiProblem(422, "UNSUPPORTED_REPORT_FORMAT", "The requested report format is not supported.")
    return envelope(request, {"format": payload.format, "content": rendered})


@router.post("/reports/export")
async def export_report(payload: ReportExportRequest, request: Request):
    enabled = request.app.state.feature_flags.report_export_enabled
    handler = require_handler(request, "report_export", feature_enabled=enabled)
    result = await invoke_handler(handler, payload.model_dump(mode="json"))
    return envelope(request, result)
