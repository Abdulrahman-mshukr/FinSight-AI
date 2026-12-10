from fastapi import APIRouter, Request
from .common import envelope

router = APIRouter()


@router.get("/dashboard/summary")
async def dashboard_summary(request: Request):
    flags = request.app.state.feature_flags
    services = request.app.state.services
    return envelope(request, {
        "data_status": "not_connected",
        "selected_company_count": None,
        "approved_source_count": None,
        "metrics": [],
        "capabilities": {
            "financial_analytics": callable(services.financial_analytics),
            "dcf_valuation": callable(services.dcf_valuation),
            "portfolio_analysis": callable(services.portfolio_analysis),
            "risk_analysis": callable(services.risk_analysis),
            "agent_runs": flags.agent_runs_enabled and callable(services.agent_run),
            "rag_retrieval": flags.rag_retrieval_enabled and callable(services.rag_retrieve),
            "report_export": flags.report_export_enabled and callable(services.report_export),
        },
        "notice": "No company, source, or database data is read by the dashboard endpoint.",
    })
