from fastapi import APIRouter, Request
from ..models import DCFValuationRequest
from .common import envelope, invoke_handler, require_handler

router = APIRouter()


@router.post("/valuation/dcf")
async def dcf_valuation(payload: DCFValuationRequest, request: Request):
    handler = require_handler(request, "dcf_valuation")
    result = await invoke_handler(handler, payload.valuation)
    return envelope(request, result)
