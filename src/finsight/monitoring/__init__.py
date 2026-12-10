"""Privacy-conscious local monitoring primitives for FinSight AI."""

from .aggregation import aggregate_events
from .adapters import monitoring_events_from_agent_response
from .collector import EventCollector
from .events import MonitoringEvent
from .redaction import redact_text, redact_value, scan_for_secrets
from .storage import LocalEventStoreError, LocalJsonlEventStore

__all__ = [
    "aggregate_events", "monitoring_events_from_agent_response", "EventCollector", "MonitoringEvent", "redact_text",
    "redact_value", "scan_for_secrets", "LocalEventStoreError", "LocalJsonlEventStore",
]
