from ..base import BaseToolAgent


class PortfolioAgent(BaseToolAgent):
    """Controlled specialist wrapper; execution is delegated to one allowlisted tool."""
    name = "portfolio"
    tool_name = "analyze_portfolio"
