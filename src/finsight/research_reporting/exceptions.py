class ResearchReportingError(RuntimeError):
    """Base error for Part 12 research and reporting operations."""


class ResearchScopeError(ResearchReportingError):
    """Raised when a request or source falls outside an approved scope."""


class EvidenceInterfaceError(ResearchReportingError):
    """Raised when an injected Part 08 RAG service does not meet the expected contract."""


class EvidenceGovernanceError(ResearchReportingError):
    """Raised when retrieved evidence fails source governance checks."""


class EvidenceInferencePermissionError(ResearchReportingError):
    """Raised when RAG retrieval is attempted without explicit embedding-inference authorisation."""


class ClaimValidationError(ResearchReportingError):
    """Raised when report claims reference invalid or unapproved evidence."""


class ReportArtifactError(ResearchReportingError):
    """Raised when a report artifact cannot be rendered or written safely."""
