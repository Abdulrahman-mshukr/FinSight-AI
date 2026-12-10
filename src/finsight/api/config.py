"""Safe defaults for the local-only FinSight API."""
from dataclasses import dataclass

API_PREFIX = "/api/v1"
MAX_REQUEST_BYTES = 2 * 1024 * 1024
ALLOWED_HOSTS = ("127.0.0.1", "localhost", "testserver", "::1")


@dataclass(frozen=True)
class FeatureFlags:
    """Sensitive capabilities remain disabled until explicitly wired and approved."""

    agent_runs_enabled: bool = False
    rag_retrieval_enabled: bool = False
    report_export_enabled: bool = False


SUPPORTED_LOCALES = (
    {
        "locale": "en-GB",
        "config_key": "en-GB",
        "language": "English",
        "direction": "ltr",
        "date_locale": "en-GB",
    },
    {
        "locale": "ar-SA",
        "config_key": "ar",
        "language": "العربية",
        "direction": "rtl",
        "date_locale": "ar-SA-u-ca-gregory-nu-arab",
    },
)
