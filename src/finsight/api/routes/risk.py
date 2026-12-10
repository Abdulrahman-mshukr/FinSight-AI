from fastapi import APIRouter, Request
from ..models import RiskAnalysisRequest
from .common import envelope, invoke_handler, require_handler

router = APIRouter()


@router.post("/risk/analyse")
async def risk_analysis(payload: RiskAnalysisRequest, request: Request):
    handler = require_handler(request, "risk_analysis")
    result = await invoke_handler(handler, payload.risk)
    return envelope(request, result)
