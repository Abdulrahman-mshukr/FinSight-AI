from fastapi import APIRouter, Request
from ..models import FinancialAnalyticsRequest
from .common import envelope, invoke_handler, require_handler

router = APIRouter()


@router.post("/analytics/financial-statements")
async def financial_statements(payload: FinancialAnalyticsRequest, request: Request):
    handler = require_handler(request, "financial_analytics")
    result = await invoke_handler(handler, {"records": payload.records})
    return envelope(request, result)
