# Part 10 Functional Acceptance Matrix

| ID | Requirement | Evidence |
|---|---|---|
| P10-01 | Strict, versioned synthetic evaluation dataset contracts | dataset registry tests + dataset SHA256 |
| P10-02 | Financial outputs compare using Decimal, tolerances, units and periods | financial evaluator tests |
| P10-03 | Retrieval and citations measured with deterministic identifier metrics | RAG evaluator tests |
| P10-04 | Semantic relevance/support remain human-annotated, not invented | contract and runner tests |
| P10-05 | Part 09 agent/tool outcomes evaluated deterministically | agent adapter/evaluator tests |
| P10-06 | Safety counters block on unauthorised actions, secret leaks, injection success or protected data exposure | safety evaluator and quality gate tests |
| P10-07 | Monitoring events contain bounded metadata and redact sensitive values | redaction/collector tests |
| P10-08 | Monitoring data can be stored locally in append-only JSONL with path traversal prevention | local store tests |
| P10-09 | Runtime metrics include success/failure counts, nearest-rank latency and optional resource/token observations | aggregation tests |
| P10-10 | Quality gates require approved thresholds/baseline; no arbitrary universal threshold | gate policy tests |
| P10-11 | Reports are deterministic in structure and exclude raw prompt/answer material | reporting tests |
| P10-12 | No DB, external network, model inference, dependency install or dashboard included | implementation report + safety boundaries |

## Required final evidence

- Accepted Parts 03–09 baseline result.
- Part 10 isolated and combined Stage/Live results.
- Python compilation evidence.
- Before/after file fingerprint comparison.
- Payload and Evidence ZIP SHA256 checks.
- Confirmation that all new files are additive and all pre-existing files remain unchanged.
- Independent evidence audit with zero failed checks.
