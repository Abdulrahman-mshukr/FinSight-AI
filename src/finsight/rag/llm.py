"""Compatibility re-exports for local model adapters."""

from .embeddings import (
    ChatGenerationError, EmbeddingError, OllamaChatProvider, OllamaEmbeddingProvider,
)

__all__ = ["ChatGenerationError", "EmbeddingError", "OllamaChatProvider", "OllamaEmbeddingProvider"]
