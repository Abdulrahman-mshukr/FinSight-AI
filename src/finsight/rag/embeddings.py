from __future__ import annotations

import math
from typing import Any, Protocol, Sequence

import httpx


class EmbeddingError(RuntimeError):
    """Embedding provider returned invalid or incomplete data."""


class ChatGenerationError(RuntimeError):
    """Local chat provider returned an invalid response."""


class EmbeddingProvider(Protocol):
    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]: ...
    def embed_query(self, text: str) -> list[float]: ...


class OllamaEmbeddingProvider:
    def __init__(
        self, model: str = "qwen3-embedding:0.6b", *,
        base_url: str = "http://127.0.0.1:11434", timeout: float = 45.0,
        expected_dimension: int | None = 1024, client: httpx.Client | None = None,
    ) -> None:
        if not model.strip():
            raise ValueError("model is required")
        if timeout <= 0:
            raise ValueError("timeout must be positive")
        if expected_dimension is not None and expected_dimension <= 0:
            raise ValueError("expected_dimension must be positive")
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.expected_dimension = expected_dimension
        self._client = client

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        if any(not isinstance(text, str) or not text.strip() for text in texts):
            raise ValueError("embedding inputs must be non-empty strings")
        owns_client = self._client is None
        client = self._client or httpx.Client(timeout=self.timeout)
        try:
            response = client.post(
                f"{self.base_url}/api/embed",
                json={"model": self.model, "input": list(texts)},
                timeout=self.timeout,
            )
            response.raise_for_status()
            payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise EmbeddingError(f"Ollama embedding request failed: {type(exc).__name__}") from exc
        finally:
            if owns_client:
                client.close()
        vectors = payload.get("embeddings") if isinstance(payload, dict) else None
        if not isinstance(vectors, list) or len(vectors) != len(texts):
            raise EmbeddingError("Ollama response count does not match input count")
        normalized: list[list[float]] = []
        dimension: int | None = self.expected_dimension
        for vector in vectors:
            if not isinstance(vector, list) or not vector:
                raise EmbeddingError("Ollama returned an empty or malformed embedding")
            try:
                values = [float(value) for value in vector]
            except (TypeError, ValueError) as exc:
                raise EmbeddingError("Ollama embedding contains a non-numeric value") from exc
            if any(not math.isfinite(value) for value in values):
                raise EmbeddingError("Ollama embedding contains a non-finite value")
            if dimension is None:
                dimension = len(values)
            if len(values) != dimension:
                raise EmbeddingError("Embedding dimension differs from the configured dimension")
            normalized.append(values)
        return normalized

    def embed_query(self, text: str) -> list[float]:
        return self.embed_documents([text])[0]


class OllamaChatProvider:
    def __init__(
        self, model: str = "qwen3:0.6b", *,
        base_url: str = "http://127.0.0.1:11434", timeout: float = 90.0,
        client: httpx.Client | None = None,
    ) -> None:
        if not model.strip() or timeout <= 0:
            raise ValueError("model and positive timeout are required")
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._client = client

    def generate(self, messages: Sequence[dict[str, str]]) -> str:
        if not messages:
            raise ValueError("messages are required")
        owns_client = self._client is None
        client = self._client or httpx.Client(timeout=self.timeout)
        try:
            response = client.post(
                f"{self.base_url}/api/chat",
                json={"model": self.model, "messages": list(messages), "stream": False,
                      "format": "json", "options": {"temperature": 0}},
                timeout=self.timeout,
            )
            response.raise_for_status()
            payload: Any = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise ChatGenerationError(f"Ollama chat request failed: {type(exc).__name__}") from exc
        finally:
            if owns_client:
                client.close()
        try:
            content = payload["message"]["content"]
        except (TypeError, KeyError) as exc:
            raise ChatGenerationError("Ollama chat response is missing message.content") from exc
        if not isinstance(content, str) or not content.strip():
            raise ChatGenerationError("Ollama chat response is empty")
        return content.strip()
