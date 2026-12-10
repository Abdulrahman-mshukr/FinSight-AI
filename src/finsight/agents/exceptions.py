class AgentError(RuntimeError):
    """Base exception for controlled agent execution."""


class AgentConfigurationError(AgentError):
    pass


class AgentPolicyError(AgentError):
    pass


class ToolRegistrationError(AgentError):
    pass


class ToolInvocationError(AgentError):
    def __init__(self, code: str, message: str, event=None):
        super().__init__(message)
        self.code = code
        self.event = event
