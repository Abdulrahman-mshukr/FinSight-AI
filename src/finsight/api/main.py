"""FastAPI application factory for the local-only FinSight AI application."""
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .config import API_PREFIX, ALLOWED_HOSTS, MAX_REQUEST_BYTES, FeatureFlags
from .errors import ApiProblem
from .middleware import RequestContextMiddleware
from .service_registry import APIServiceRegistry
from .routes import (
    system, dashboard, analytics, valuation, portfolio, risk, agents, rag, reports,
)


def create_app(
    services: APIServiceRegistry | None = None,
    feature_flags: FeatureFlags | None = None,
) -> FastAPI:
    app = FastAPI(
        title="FinSight AI - Financial Intelligence API",
        version="1.0.0",
        docs_url="/api/docs",
        redoc_url=None,
        openapi_url="/api/openapi.json",
    )
    app.state.services = services or APIServiceRegistry()
    app.state.feature_flags = feature_flags or FeatureFlags()

    app.add_middleware(RequestContextMiddleware, max_request_bytes=MAX_REQUEST_BYTES)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=list(ALLOWED_HOSTS))

    @app.exception_handler(ApiProblem)
    async def api_problem_handler(request: Request, exc: ApiProblem):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "request_id": getattr(request.state, "request_id", "unknown"),
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "details": exc.details or {},
                },
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, exc: RequestValidationError):
        # Do not echo submitted values, which may contain sensitive financial data.
        return JSONResponse(
            status_code=422,
            content={
                "request_id": getattr(request.state, "request_id", "unknown"),
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "The request does not match the API contract.",
                    "details": {"issues": [
                        {"location": [str(part) for part in item.get("loc", [])],
                         "type": str(item.get("type", "validation_error"))}
                        for item in exc.errors()
                    ]},
                },
            },
        )

    @app.exception_handler(Exception)
    async def unexpected_error_handler(request: Request, exc: Exception):
        return JSONResponse(
            status_code=500,
            content={
                "request_id": getattr(request.state, "request_id", "unknown"),
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "An unexpected local API error occurred.",
                    "details": {},
                },
            },
        )

    for router in (
        system.router, dashboard.router, analytics.router, valuation.router,
        portfolio.router, risk.router, agents.router, rag.router, reports.router,
    ):
        app.include_router(router, prefix=API_PREFIX)

    return app


# Importing this module creates only an in-memory ASGI app. It does not start a
# server, connect to PostgreSQL, read source registries, or initialise models.
app = create_app()
