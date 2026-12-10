import httpx
import pytest

from finsight.rag.embeddings import (
    ChatGenerationError, EmbeddingError, OllamaChatProvider, OllamaEmbeddingProvider,
)


def test_ollama_embedding_provider_uses_mock_transport():
    def handler(request):
        assert request.url.path == "/api/embed"
        return httpx.Response(200, json={"embeddings": [[0.1, 0.2], [0.3, 0.4]]})
    client = httpx.Client(transport=httpx.MockTransport(handler))
    provider = OllamaEmbeddingProvider(expected_dimension=2, client=client)
    assert provider.embed_documents(["alpha", "beta"]) == [[0.1, 0.2], [0.3, 0.4]]
    client.close()


def test_embedding_response_count_must_match():
    client = httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, json={"embeddings": [[1, 0]]})))
    provider = OllamaEmbeddingProvider(expected_dimension=2, client=client)
    with pytest.raises(EmbeddingError, match="count"):
        provider.embed_documents(["one", "two"])
    client.close()


def test_embedding_dimension_is_validated():
    client = httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, json={"embeddings": [[1, 0, 0]]})))
    provider = OllamaEmbeddingProvider(expected_dimension=2, client=client)
    with pytest.raises(EmbeddingError, match="dimension"):
        provider.embed_query("one")
    client.close()


def test_empty_text_input_is_rejected():
    provider = OllamaEmbeddingProvider(expected_dimension=2)
    with pytest.raises(ValueError, match="non-empty"):
        provider.embed_documents([""])


def test_empty_embedding_batch_returns_empty():
    provider = OllamaEmbeddingProvider(expected_dimension=2)
    assert provider.embed_documents([]) == []


def test_chat_provider_uses_mock_transport():
    def handler(request):
        assert request.url.path == "/api/chat"
        body = request.read().decode()
        assert '"stream":false' in body
        return httpx.Response(200, json={"message": {"content": "{\"answer\":\"ok\"}"}})
    client = httpx.Client(transport=httpx.MockTransport(handler))
    provider = OllamaChatProvider(client=client)
    assert "ok" in provider.generate([{"role": "user", "content": "test"}])
    client.close()


def test_chat_provider_rejects_missing_content():
    client = httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, json={"message": {}})))
    provider = OllamaChatProvider(client=client)
    with pytest.raises(ChatGenerationError, match="missing"):
        provider.generate([{"role": "user", "content": "test"}])
    client.close()
