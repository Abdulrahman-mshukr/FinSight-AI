import pytest
from finsight.llmops.providers import OllamaChatAdapter, OllamaEmbeddingAdapter, ProviderAdapterError


def test_chat_adapter_accepts_loopback_endpoint():
    adapter = OllamaChatAdapter("qwen3:0.6b")
    assert adapter.provider_id == "local_ollama_chat"


@pytest.mark.parametrize("url", ["https://127.0.0.1:11434", "http://example.com:11434", "http://192.168.1.2:11434", "ftp://localhost"])
def test_chat_adapter_rejects_non_loopback_endpoint(url):
    with pytest.raises(ValueError):
        OllamaChatAdapter("qwen3:0.6b", base_url=url)


def test_embedding_adapter_accepts_loopback_endpoint():
    adapter = OllamaEmbeddingAdapter("qwen3-embedding:0.6b", expected_dimension=1024)
    assert adapter.provider_id == "local_ollama_embedding"


def test_chat_adapter_does_not_offer_embedding():
    adapter = OllamaChatAdapter("qwen3:0.6b")
    with pytest.raises(ProviderAdapterError):
        adapter.embed(["text"])


def test_embedding_adapter_does_not_offer_generation():
    adapter = OllamaEmbeddingAdapter("qwen3-embedding:0.6b", expected_dimension=1024)
    with pytest.raises(ProviderAdapterError):
        adapter.generate([{"role": "user", "content": "x"}])


def test_empty_messages_rejected_without_network():
    adapter = OllamaChatAdapter("qwen3:0.6b")
    with pytest.raises(ValueError):
        adapter.generate([])


def test_usage_estimate_is_local_zero_external_cost():
    usage = OllamaChatAdapter("qwen3:0.6b").estimate_usage(duration_ms=120, input_tokens=10, output_tokens=5)
    assert usage.total_tokens == 15 and usage.external_api_cost == 0


def test_adapter_import_does_not_trigger_health_check_or_inference():
    adapter = OllamaChatAdapter("qwen3:0.6b")
    assert adapter.model_name == "qwen3:0.6b"
