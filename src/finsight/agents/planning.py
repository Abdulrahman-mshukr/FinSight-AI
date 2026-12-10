from __future__ import annotations

from .contracts import AgentRunRequest
from .exceptions import AgentConfigurationError

AGENT_ORDER = ("financial_research", "financial_analysis", "valuation", "portfolio", "risk", "forecasting")
KEYWORDS = {
    "financial_research": ("research", "document", "report", "evidence", "filing", "بحث", "مستند", "تقرير", "دليل", "إفصاح"),
    "financial_analysis": ("financial analysis", "ratio", "statement", "profitability", "liquidity", "تحليل مالي", "نسب", "قوائم", "ربحية", "سيولة"),
    "valuation": ("valuation", "dcf", "intrinsic value", "fair value", "تقييم", "القيمة العادلة", "التدفقات النقدية المخصومة"),
    "portfolio": ("portfolio", "allocation", "holdings", "performance", "محفظة", "توزيع الأصول", "المراكز", "الأداء"),
    "risk": ("risk", "var", "cvar", "volatility", "drawdown", "مخاطر", "تقلب", "السحب الأقصى"),
    "forecasting": ("forecast", "forecasting", "prediction", "backtest", "تنبؤ", "توقع", "اختبار رجعي"),
}


def plan_agents(request: AgentRunRequest) -> list[str]:
    if request.requested_agents:
        selected = list(request.requested_agents)
    elif request.task_type:
        task = request.task_type.strip().lower()
        if task in AGENT_ORDER:
            selected = [task]
        elif task in {"comprehensive", "full_analysis"}:
            selected = [name for name in AGENT_ORDER if name in request.agent_inputs]
        else:
            raise AgentConfigurationError(f"Unsupported task_type: {request.task_type}")
    else:
        text = request.question.casefold()
        selected = [name for name in AGENT_ORDER if any(keyword.casefold() in text for keyword in KEYWORDS[name])]
        if not selected and "company" in text or (not selected and "شركة" in text):
            selected = ["financial_research"]
    if len(selected) > 6:
        raise AgentConfigurationError("A run may contain at most six specialist agents")
    return selected
