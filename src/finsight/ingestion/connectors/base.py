from __future__ import annotations

import email.utils
import json
import re
import time
from decimal import Decimal
from dataclasses import dataclass
from typing import Callable

import httpx


class ConnectorError(RuntimeError):
    pass


class ConnectorApprovalError(ConnectorError):
    pass


@dataclass(frozen=True)
class RetryPolicy:
    max_attempts: int = 4
    base_delay_seconds: float = 0.5
    max_delay_seconds: float = 8.0
    retry_statuses: frozenset[int] = frozenset({429, 500, 502, 503, 504})

    def delay(self, attempt: int, retry_after: str | None = None) -> float:
        if retry_after:
            try:
                return min(self.max_delay_seconds, max(0.0, float(retry_after)))
            except ValueError:
                try:
                    parsed = email.utils.parsedate_to_datetime(retry_after)
                    return min(self.max_delay_seconds, max(0.0, parsed.timestamp() - time.time()))
                except (TypeError, ValueError, OverflowError):
                    pass
        return min(self.max_delay_seconds, self.base_delay_seconds * (2 ** max(0, attempt - 1)))


class RateLimiter:
    def __init__(self, min_interval_seconds: float = 0.25, sleeper: Callable[[float], None] = time.sleep):
        if min_interval_seconds <= 0:
            raise ValueError("min_interval_seconds must be positive")
        self.min_interval = min_interval_seconds
        self.sleeper = sleeper
        self._last_request: float | None = None

    def wait(self) -> None:
        now = time.monotonic()
        if self._last_request is not None:
            remaining = self.min_interval - (now - self._last_request)
            if remaining > 0:
                self.sleeper(remaining)
        self._last_request = time.monotonic()


class JsonHttpClient:
    """Small GET-only HTTP client with bounded retries and an injectable transport."""

    def __init__(
        self,
        *,
        user_agent: str,
        base_url: str,
        timeout_seconds: float = 15.0,
        max_response_bytes: int = 50 * 1024 * 1024,
        rate_limiter: RateLimiter | None = None,
        retry_policy: RetryPolicy | None = None,
        transport: httpx.BaseTransport | None = None,
        sleeper: Callable[[float], None] = time.sleep,
    ) -> None:
        normalized_agent = user_agent.strip() if isinstance(user_agent, str) else ""
        has_identity = re.search(r"FinSightAI/\d+\.\d+(?:\.\d+)?", normalized_agent, re.IGNORECASE)
        has_contact = re.search(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", normalized_agent, re.IGNORECASE)
        if not has_identity or not has_contact:
            raise ValueError("User-Agent must include FinSightAI/version and a valid contact email")
        self.user_agent = normalized_agent
        if not isinstance(max_response_bytes, int) or max_response_bytes <= 0:
            raise ValueError("max_response_bytes must be a positive integer")
        self.max_response_bytes = max_response_bytes
        self.base_url = base_url.rstrip("/")
        self.rate_limiter = rate_limiter or RateLimiter()
        self.retry_policy = retry_policy or RetryPolicy()
        self.sleeper = sleeper
        self.client = httpx.Client(
            base_url=self.base_url,
            headers={"User-Agent": self.user_agent, "Accept": "application/json"},
            timeout=httpx.Timeout(timeout_seconds, connect=min(timeout_seconds, 5.0)),
            follow_redirects=False,
            transport=transport,
        )

    def get_json_with_bytes(self, path: str) -> tuple[dict, bytes]:
        """GET a JSON document and return both parsed data and exact response bytes."""
        last_error: Exception | None = None
        for attempt in range(1, self.retry_policy.max_attempts + 1):
            self.rate_limiter.wait()
            try:
                response = self.client.get(path)
                if response.status_code in self.retry_policy.retry_statuses:
                    if attempt == self.retry_policy.max_attempts:
                        response.raise_for_status()
                    delay = self.retry_policy.delay(attempt, response.headers.get("Retry-After"))
                    self.sleeper(delay)
                    continue
                response.raise_for_status()
                raw_bytes = bytes(response.content)
                if not raw_bytes:
                    raise ConnectorError("Source returned an empty JSON response")
                if len(raw_bytes) > self.max_response_bytes:
                    raise ConnectorError(
                        f"Source response exceeds the configured {self.max_response_bytes}-byte limit"
                    )
                try:
                    payload = json.loads(response.text, parse_float=Decimal)
                except (ValueError, UnicodeDecodeError) as exc:
                    raise ConnectorError("Source returned invalid JSON") from exc
                if not isinstance(payload, dict):
                    raise ConnectorError("Source JSON root must be an object")
                return payload, raw_bytes
            except httpx.HTTPStatusError:
                raise
            except (httpx.TimeoutException, httpx.NetworkError) as exc:
                last_error = exc
                if attempt == self.retry_policy.max_attempts:
                    break
                self.sleeper(self.retry_policy.delay(attempt))
        raise ConnectorError(f"HTTP request failed after {self.retry_policy.max_attempts} attempts: {last_error}")

    def get_json(self, path: str) -> dict:
        payload, _ = self.get_json_with_bytes(path)
        return payload

    def close(self) -> None:
        self.client.close()

    def __enter__(self) -> "JsonHttpClient":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
