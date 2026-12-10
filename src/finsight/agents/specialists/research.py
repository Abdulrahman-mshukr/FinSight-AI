from ..base import BaseToolAgent


class FinancialResearchAgent(BaseToolAgent):
    """Controlled specialist wrapper; execution is delegated to one allowlisted tool."""
    name = "financial_research"
    tool_name = "search_documents"
