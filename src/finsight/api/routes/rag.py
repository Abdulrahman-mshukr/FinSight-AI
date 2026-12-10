from fastapi import APIRouter, Request
from ..models import RAGRetrieveRequest
from .common import envelope, invoke_handler, require_handler

router = APIRouter()


@router.post("/rag/retrieve")
async def rag_retrieve(payload: RAGRetrieveRequest, request: Request):
    enabled = request.app.state.feature_flags.rag_retrieval_enabled
    handler = require_handler(request, "rag_retrieve", feature_enabled=enabled)
    result = await invoke_handler(handler, {
        "query": payload.query,
        "metadata_filters": payload.metadata_filters,
        "allow_embedding_inference": False,
    })
    return envelope(request, result)
