from ..base import BaseToolAgent


class ValuationAgent(BaseToolAgent):
    """Controlled specialist wrapper; execution is delegated to one allowlisted tool."""
    name = "valuation"
    tool_name = "calculate_dcf"
