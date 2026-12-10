from __future__ import annotations

from collections import Counter
from typing import Iterable

from finsight.evaluation.metrics import percentile
from .events import MonitoringEvent


def aggregate_events(events: Iterable[MonitoringEvent]) -> dict:
    rows = list(events)
    durations = [item.duration_ms for item in rows]
    statuses = Counter(item.status for item in rows)
    errors = Counter(item.error_code for item in rows if item.error_code)
    total = len(rows)
    successful = statuses.get("succeeded", 0)
    failed = sum(statuses.get(key, 0) for key in ("failed", "blocked", "timed_out", "cancelled"))
    retries = sum(item.retry_count for item in rows)
    tokens = [item.token_count for item in rows if item.token_count is not None]
    cpu = [item.cpu_percent for item in rows if item.cpu_percent is not None]
    memory = [item.memory_mb for item in rows if item.memory_mb is not None]
    return {
        "event_count": total,
        "success_count": successful,
        "failure_count": failed,
        "success_rate": successful / total if total else 0.0,
        "failure_rate": failed / total if total else 0.0,
        "latency_p50_ms": percentile(durations, 50),
        "latency_p95_ms": percentile(durations, 95),
        "total_retries": retries,
        "token_count_observed_total": sum(tokens) if tokens else None,
        "cpu_percent_average": sum(cpu) / len(cpu) if cpu else None,
        "memory_mb_average": sum(memory) / len(memory) if memory else None,
        "status_counts": dict(sorted(statuses.items())),
        "error_counts": dict(sorted(errors.items())),
    }
