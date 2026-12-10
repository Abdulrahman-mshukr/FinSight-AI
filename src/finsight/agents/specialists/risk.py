from ..base import BaseToolAgent


class RiskAgent(BaseToolAgent):
    """Controlled specialist wrapper; execution is delegated to one allowlisted tool."""
    name = "risk"
    tool_name = "calculate_risk_metrics"
