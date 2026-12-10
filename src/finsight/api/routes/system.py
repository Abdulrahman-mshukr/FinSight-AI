from fastapi import APIRouter, Request
from .common import envelope, get_services
from ..config import API_PREFIX, SUPPORTED_LOCALES

router = APIRouter()


@router.get("/health/live")
async def health_live(request: Request):
    return envelope(request, {"status": "live", "mode": "local-only"})


@router.get("/system/capabilities")
async def capabilities(request: Request):
    services = get_services(request)
    flags = request.app.state.feature_flags
    items = {
        "financial_analytics": callable(services.financial_analytics),
        "dcf_valuation": callable(services.dcf_valuation),
        "portfolio_analysis": callable(services.portfolio_analysis),
        "risk_analysis": callable(services.risk_analysis),
        "agent_runs": flags.agent_runs_enabled and callable(services.agent_run),
        "rag_retrieval": flags.rag_retrieval_enabled and callable(services.rag_retrieve),
        "report_composition": callable(services.report_compose),
        "report_rendering": True,
        "report_export": flags.report_export_enabled and callable(services.report_export),
    }
    return envelope(request, {
        "api_prefix": API_PREFIX,
        "local_only": True,
        "database_connections_on_startup": False,
        "model_or_provider_execution_on_startup": False,
        "features": items,
        "deferred_dependencies": True,
    })


@router.get("/settings/locales")
async def locales(request: Request):
    return envelope(request, {"default_locale": "en-GB", "locales": list(SUPPORTED_LOCALES)})
