# FinSight AI — Part 11: LLMOps

This additive package provides local-only LLMOps foundations: provider adapters over the existing Part 08 Ollama adapters, immutable model and prompt descriptors, agent-graph fingerprints, append-only experiment and trace ledgers, resource usage estimates, release/rollback governance and a local-only policy.

## Safety and execution boundaries

- No dependency, tool, model, font or external component is installed or updated.
- No model weights are loaded and no inference is executed by the implementation builder or tests.
- Provider `health_check`, `generate` and `embed` methods are explicit operations; they are not called at import, registration or test collection time.
- Provider endpoints are restricted to HTTP loopback.
- No cloud provider, paid API or SaaS tracking backend is enabled.
- No PostgreSQL connection, read, write or migration is performed; no new migration is included.
- No Docker operation occurs.
- Experiment and trace ledgers store bounded metadata, hashes and metrics only; raw prompts, raw answers, secrets and hidden reasoning are excluded/redacted.
- Registries are local files. Model weights are never copied by the registry.
- Release activation and rollback require a human approval reference and passing evaluation/security gates.

## Key modules

`providers.py` bridges the existing Part 08 Ollama adapters; `model_registry.py` records model metadata only; `prompt_registry.py` verifies content hashes without modifying prompt files; `agent_versioning.py` fingerprints agent graph configurations; `experiments.py` and `tracing.py` use append-only local JSONL; `releases.py` records the human-gated lifecycle; `resources.py` calculates measured resource estimates without inventing tariff or power data.

The 16 starter prompt templates are versioned v1 examples in en-GB and ar-SA. They are catalogue content only and are not automatically activated.
