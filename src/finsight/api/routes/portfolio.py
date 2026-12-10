from fastapi import APIRouter, Request
from ..models import PortfolioAnalysisRequest
from .common import envelope, invoke_handler, require_handler

router = APIRouter()


@router.post("/portfolios/analyse")
async def portfolio_analysis(payload: PortfolioAnalysisRequest, request: Request):
    handler = require_handler(request, "portfolio_analysis")
    result = await invoke_handler(handler, payload.portfolio)
    return envelope(request, result)
