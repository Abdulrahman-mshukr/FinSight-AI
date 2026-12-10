from ..base import BaseToolAgent


class ForecastingAgent(BaseToolAgent):
    """Controlled specialist wrapper; execution is delegated to one allowlisted tool."""
    name = "forecasting"
    tool_name = "run_forecast"
