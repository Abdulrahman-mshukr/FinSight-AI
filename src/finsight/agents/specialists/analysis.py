from ..base import BaseToolAgent


class FinancialAnalysisAgent(BaseToolAgent):
    """Controlled specialist wrapper; execution is delegated to one allowlisted tool."""
    name = "financial_analysis"
    tool_name = "analyze_financials"
