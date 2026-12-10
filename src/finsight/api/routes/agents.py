from fastapi import APIRouter, Request
from ..models import AgentRunRequest
from .common import envelope, invoke_handler, require_handler

router = APIRouter()


@router.post("/agents/runs")
async def agent_run(payload: AgentRunRequest, request: Request):
    enabled = request.app.state.feature_flags.agent_runs_enabled
    handler = require_handler(request, "agent_run", feature_enabled=enabled)
    result = await invoke_handler(handler, payload.model_dump(mode="json"))
    return envelope(request, result)
