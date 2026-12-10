from __future__ import annotations

from typing import Any, Protocol, Sequence, runtime_checkable
from urllib.parse import urlparse

from .contracts import ProviderHealth, UsageEstimate


class ProviderAdapterError(RuntimeError):
    pass


@runtime_checkable
class ProviderAdapter(Protocol):
    provider_id: str
    model_name: str

    def generate(self, messages: Sequence[dict[str, str]], config: dict[str, Any] | None = None) -> str: ...
    def embed(self, texts: Sequence[str], config: dict[str, Any] | None = None) -> list[list[float]]: ...
    def health_check(self) -> ProviderHealth: ...
    def estimate_usage(self, *, duration_ms: float, input_tokens: int | None = None,
                       output_tokens: int | None = None, peak_memory_mb: float | None = None) -> UsageEstimate: ...


def _assert_loopback(base_url: str) -> None:
    parsed = urlparse(base_url)
    if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("LLMOps provider endpoint must use HTTP loopback only")


class OllamaChatAdapter:
    """Thin adapter over the existing Part 08 OllamaChatProvider; no SDK is added."""

    provider_id = "local_ollama_chat"

    def __init__(self, model: str, *, base_url: str = "http://127.0.0.1:11434", timeout: float = 90.0) -> None:
        if not model.strip() or timeout <= 0:
            raise ValueError("model and positive timeout are required")
        _assert_loopback(base_url)
        self.model_name, self.base_url, self.timeout = model, base_url.rstrip("/"), timeout

    def generate(self, messages: Sequence[dict[str, str]], config: dict[str, Any] | None = None) -> str:
        if not messages:
            raise ValueError("messages are required")
        from finsight.rag.embeddings import OllamaChatProvider
        temperature = 0 if config is None else config.get("temperature", 0)
        if not isinstance(temperature, (int, float)) or temperature != 0:
            raise ValueError("the existing Part 08 Ollama adapter uses deterministic temperature 0")
        # Existing Part 08 adapter controls transport; no vendor SDK or alternate endpoint.
        provider = OllamaChatProvider(self.model_name, base_url=self.base_url, timeout=self.timeout)
        return provider.generate(messages)

    def embed(self, texts: Sequence[str], config: dict[str, Any] | None = None) -> list[list[float]]:
        raise ProviderAdapterError("chat provider does not expose embedding capability")

    def health_check(self) -> ProviderHealth:
        import httpx
        try:
            with httpx.Client(timeout=min(self.timeout, 5.0)) as client:
                response = client.get(f"{self.base_url}/api/tags")
            return ProviderHealth(provider=self.provider_id, endpoint=self.base_url,
                                  available=response.status_code == 200, status_code=response.status_code,
                                  detail_code=None if response.status_code == 200 else "OLLAMA_HTTP_ERROR")
        except httpx.HTTPError as exc:
            return ProviderHealth(provider=self.provider_id, endpoint=self.base_url,
                                  available=False, detail_code=f"{type(exc).__name__}")

    def estimate_usage(self, *, duration_ms: float, input_tokens: int | None = None,
                       output_tokens: int | None = None, peak_memory_mb: float | None = None) -> UsageEstimate:
        total = None if input_tokens is None and output_tokens is None else (input_tokens or 0) + (output_tokens or 0)
        return UsageEstimate(duration_ms=duration_ms, input_tokens=input_tokens, output_tokens=output_tokens,
                             total_tokens=total, peak_memory_mb=peak_memory_mb, external_api_cost=0)


class OllamaEmbeddingAdapter:
    """Thin adapter over the existing Part 08 OllamaEmbeddingProvider."""

    provider_id = "local_ollama_embedding"

    def __init__(self, model: str, *, base_url: str = "http://127.0.0.1:11434",
                 expected_dimension: int | None = None, timeout: float = 45.0) -> None:
        if not model.strip() or timeout <= 0:
            raise ValueError("model and positive timeout are required")
        _assert_loopback(base_url)
        self.model_name, self.base_url, self.expected_dimension, self.timeout = model, base_url.rstrip("/"), expected_dimension, timeout

    def embed(self, texts: Sequence[str], config: dict[str, Any] | None = None) -> list[list[float]]:
        if not texts:
            return []
        from finsight.rag.embeddings import OllamaEmbeddingProvider
        provider = OllamaEmbeddingProvider(self.model_name, base_url=self.base_url,
                                           expected_dimension=self.expected_dimension, timeout=self.timeout)
        return provider.embed_documents(texts)

    def generate(self, messages: Sequence[dict[str, str]], config: dict[str, Any] | None = None) -> str:
        raise ProviderAdapterError("embedding provider does not expose chat capability")

    def health_check(self) -> ProviderHealth:
        import httpx
        try:
            with httpx.Client(timeout=min(self.timeout, 5.0)) as client:
                response = client.get(f"{self.base_url}/api/tags")
            return ProviderHealth(provider=self.provider_id, endpoint=self.base_url,
                                  available=response.status_code == 200, status_code=response.status_code,
                                  detail_code=None if response.status_code == 200 else "OLLAMA_HTTP_ERROR")
        except httpx.HTTPError as exc:
            return ProviderHealth(provider=self.provider_id, endpoint=self.base_url,
                                  available=False, detail_code=f"{type(exc).__name__}")

    def estimate_usage(self, *, duration_ms: float, input_tokens: int | None = None,
                       output_tokens: int | None = None, peak_memory_mb: float | None = None) -> UsageEstimate:
        total = None if input_tokens is None and output_tokens is None else (input_tokens or 0) + (output_tokens or 0)
        return UsageEstimate(duration_ms=duration_ms, input_tokens=input_tokens, output_tokens=output_tokens,
                             total_tokens=total, peak_memory_mb=peak_memory_mb, external_api_cost=0)
