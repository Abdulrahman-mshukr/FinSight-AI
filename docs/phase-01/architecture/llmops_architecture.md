# LLMOps Architecture

## 1. Scope

Manage model/provider configuration, prompt versions, embedding configuration, agent graph versions, experiment records, traces, evaluation results and release gates.

## 2. Provider abstraction

Define a common adapter:

- `generate(messages, config) -> ModelResponse`
- `embed(texts, config) -> EmbeddingBatch`
- `health_check() -> ProviderStatus`
- `estimate_usage(request, response) -> UsageRecord`

Provider-specific code remains under `ai/providers/`. No application service imports a vendor SDK directly. MVP activates a local provider only after model license and hardware benchmarks pass. Cloud providers with paid usage are excluded by policy.

## 3. Versioned artifacts

- model identifier + revision + weight checksum + license URL
- tokenizer/version and inference settings
- embedding model/revision/dimension/normalization
- prompt ID/version/hash/change note
- RAG parser/chunking/retrieval/reranker config version
- agent graph version and tool schema versions
- evaluation dataset version and evaluator config

## 4. Prompt management

Keep separate prompt files per agent/task. Each prompt has ID, version, language, purpose, expected input/output schema, safety constraints, created date and evaluation result. Do not keep all system instructions in one oversized file.

## 5. Experiment tracking

MLflow local tracking is the preferred candidate for experiments. Record model, prompt, embedding model, retrieval config, parameters, metrics, artifacts, token usage if available and run duration. Remote MLflow SaaS is not required.

## 6. Observability

OpenTelemetry-compatible spans for request → API → Orchestrator → Agent node → tool → retrieval → model → report. Local exporter/storage first. Redact secrets and sensitive personal data. Do not record hidden chain-of-thought.

## 7. Cost model

For local inference, monetary API cost may be zero, while compute, electricity, storage and hardware still have operating costs. Track tokens, elapsed time, peak memory/VRAM and per-run resource estimates. Any capability requiring a paid remote API, subscription, license fee or usage charge is prohibited; defer it or use clearly labeled Synthetic Data.

## 8. Release lifecycle

Draft → unit/integration tests → AI evaluation → security review → quality gates → human approval → activate version → monitor → rollback if needed. Prompt/model changes are software changes and require review.

## 9. Local-only policy

No paid telemetry, managed model registry, cloud inference or hosted prompt service is allowed. Use local/free components only; defer capabilities without a suitable free option. Store artifacts on D: according to the project's data policy.
