# Part 11 Functional Acceptance Matrix

| Area | Acceptance evidence |
|---|---|
| Provider abstraction | Structural protocol checks, loopback-only endpoint validation, lazy delegation to Part 08 adapter |
| Model registry | Strict schema, immutable ID/revision, optional weight hash verification, no weight loading |
| Prompt registry | Safe relative path, immutable content hash validation, bilingual v1 catalogue |
| Agent graph versioning | Canonical JSON SHA-256, immutable graph/version uniqueness |
| Experiment tracking | Append-only JSONL, unique run IDs, finite metrics, metadata redaction |
| Tracing | Parent/trace relationships, measured durations, secret/prompt/reasoning redaction |
| Resource tracking | Explicit measurements, optional energy calculation, tariff/currency required for energy cost |
| Release governance | State transitions gated by validation, evaluation, security review and human approval |
| Privacy | No raw prompt/answer fields, sensitive keys redacted, local-only persistence |
| Compatibility | Python 3.12, Pydantic v2, existing Part 08/10 interfaces; no added dependencies |
