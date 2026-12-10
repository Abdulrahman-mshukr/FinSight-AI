from typing import Any
from fastapi import Request
from ..errors import ApiProblem
from ..serialisation import to_jsonable


def request_id(request: Request) -> str:
    return getattr(request.state, "request_id", "unknown")


def envelope(request: Request, data: Any) -> dict[str, Any]:
    return {
        "request_id": request_id(request),
        "data": to_jsonable(data),
        "meta": {"api_version": "v1"},
    }


def get_services(request: Request):
    return request.app.state.services


def require_handler(request: Request, name: str, feature_enabled: bool = True):
    if not feature_enabled:
        raise ApiProblem(503, "FEATURE_DISABLED", "This capability is disabled by the local governance policy.")
    handler = getattr(get_services(request), name, None)
    if not callable(handler):
        raise ApiProblem(503, "SERVICE_NOT_CONFIGURED", "The requested local service is not configured.")
    return handler


async def invoke_handler(handler, payload: dict[str, Any]) -> Any:
    import inspect
    try:
        result = handler(payload)
        if inspect.isawaitable(result):
            result = await result
        return result
    except ApiProblem:
        raise
    except Exception:
        raise ApiProblem(500, "SERVICE_EXECUTION_FAILED", "The local service could not complete the request.")
