import pytest
from pydantic import ValidationError
from finsight.llmops.contracts import ModelDescriptor, PromptDescriptor, ExperimentRecord, UsageEstimate, ResourceUsage


def test_chat_model_descriptor_accepts_local_candidate():
    item = ModelDescriptor(model_id="chat-qwen", model_name="qwen3:0.6b", model_revision="r1", category="chat")
    assert item.provider == "local_ollama" and item.status == "candidate"


def test_embedding_model_requires_dimensions():
    with pytest.raises(ValidationError):
        ModelDescriptor(model_id="emb", model_name="qwen3-embedding", model_revision="r1", category="embedding")


@pytest.mark.parametrize("provider", ["openai", "cloud", "remote", "local_http"])
def test_only_local_ollama_provider_is_accepted(provider):
    with pytest.raises(ValidationError):
        ModelDescriptor(model_id="m", model_name="m", provider=provider, model_revision="r1", category="chat")


def test_embedding_model_accepts_explicit_dimension():
    item = ModelDescriptor(model_id="e", model_name="embed", model_revision="r1", category="embedding", dimensions=1024)
    assert item.dimensions == 1024


def test_chat_model_rejects_embedding_dimensions():
    with pytest.raises(ValidationError):
        ModelDescriptor(model_id="c", model_name="chat", model_revision="r1", category="chat", dimensions=1024)


def test_weights_hash_must_be_sha256():
    with pytest.raises(ValidationError):
        ModelDescriptor(model_id="c", model_name="chat", model_revision="r1", category="chat", weights_sha256="bad")


def test_model_artifact_path_rejects_traversal():
    with pytest.raises(ValidationError):
        ModelDescriptor(model_id="c", model_name="chat", model_revision="r1", category="chat", artifact_relative_path="../secret.bin")


def test_prompt_descriptor_requires_hash_and_locale():
    with pytest.raises(ValidationError):
        PromptDescriptor(prompt_id="p", version="v1", agent_name="risk", locale="fr", purpose="test", template_relative_path="p.md", content_sha256="bad", change_note="first")


def test_experiment_metrics_reject_non_finite_values():
    with pytest.raises(ValidationError):
        ExperimentRecord(experiment_name="x", metrics={"m": float("nan")})


def test_usage_estimate_rejects_external_paid_cost():
    with pytest.raises(ValidationError):
        UsageEstimate(duration_ms=1, external_api_cost=0.01)


def test_usage_energy_cost_requires_currency():
    with pytest.raises(ValidationError):
        UsageEstimate(duration_ms=1, energy_cost=0.1)


def test_usage_zero_external_cost_is_valid():
    assert UsageEstimate(duration_ms=10).external_api_cost == 0


def test_resource_usage_rejects_cpu_over_100():
    with pytest.raises(ValidationError):
        ResourceUsage(duration_ms=1, average_cpu_percent=101)
