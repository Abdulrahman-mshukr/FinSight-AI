# Part 11 Methodology

1. Identify every model by immutable model ID and revision. Unknown licences remain `UNVERIFIED`; candidates are not approved by default.
2. Verify model weights only when a local artifact path and an independently captured SHA-256 are supplied. Ollama-managed weights may be recorded as metadata without copying them.
3. Version prompts by agent and locale. A prompt descriptor binds a version to the SHA-256 of its UTF-8 content. New content uses a new version and path.
4. Fingerprint agent-graph definitions with canonical JSON (sorted keys, no NaN) and include tool schema versions.
5. Track experiment metadata in append-only JSONL. Never persist raw input, response or private reasoning content.
6. Record traces as parent-linked spans. Sensitive tag keys are redacted; durations are measured with a monotonic clock.
7. Resource and energy estimates require explicit measured values. Energy cost is calculated only when a tariff and ISO currency are explicitly supplied. External API cost is always zero under policy.
8. Release lifecycle requires validation, passing Part 10 evaluation, passing security review, a human approval reference, then explicit release. Rollback is an append-only event with a separate approval reference.
9. Initial provider health checks and inference are not invoked automatically. A local model cannot be marked approved without licence and hardware review.
