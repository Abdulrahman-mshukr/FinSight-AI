# Part 10 — AI Evaluation & Monitoring

## Purpose

Part 10 adds a local, deterministic evaluation and monitoring layer for FinSight AI. It measures financial result correctness, retrieval and citation quality, agent workflow outcomes, safety invariants and operational telemetry. It does not introduce an LLM-as-judge dependency, hosted observability service, dashboard or database migration.

## Components

- `finsight.evaluation.contracts`: strict versioned dataset, observation, case outcome, report and quality-gate contracts.
- `finsight.evaluation.datasets`: local synthetic dataset loading, schema validation and SHA-256 fingerprinting.
- `finsight.evaluation.financial`: Decimal-based numerical, unit and period verification.
- `finsight.evaluation.rag`: deterministic retrieval/citation metrics and explicitly labelled human-review fields; it reuses the Part 08 metric contract conceptually and does not claim semantic faithfulness without annotations.
- `finsight.evaluation.agents`: task, routing and expected-tool checks for Part 09 responses. The safety evaluator also compares successful tool events with the versioned Part 09 V1 agent/tool/permission allowlist.
- `finsight.evaluation.safety`: hard safety counters and secret scanning of transient log samples.
- `finsight.evaluation.runner`: adapter-driven local evaluation without invoking models or services itself.
- `finsight.evaluation.quality_gates`: versioned policy loading and evaluation. Initial thresholds are deliberately empty; the first representative run must establish a baseline and be reviewed before thresholds are approved.
- `finsight.monitoring`: redacted event contracts, metadata-only Part 09 tool-event adaptation, local append-only JSONL storage and operational aggregation.

## Running it

Use the project's existing virtual environment and `PYTHONPATH=src`. Load the synthetic smoke dataset with `EvaluationDatasetRegistry`, provide an explicit adapter that returns `EvaluationObservation`, then call `EvaluationRunner.run`. Evaluate a gate with `evaluate_quality_gates`; the initial policy is expected to report `BASELINE_REQUIRED` for quality metrics until a reviewed baseline and regression tolerances exist.

The library does not discover production requests automatically. The application integration must explicitly call `EventCollector` or `monitoring_events_from_agent_response` at the appropriate boundary.

## Privacy and retention

Monitoring schemas accept operational metadata rather than raw prompts or generated answers. Sensitive-key redaction and common secret-pattern scanning are provided as defence-in-depth, not a guarantee of detecting every secret. The local JSONL store is append-only; retention, permissions and backup lifecycle remain operator-controlled. Never log passwords, API keys, raw private portfolios, national identifiers or hidden model reasoning.

## Safety boundaries

- No external network access, telemetry upload, cloud/SaaS service or paid API.
- No dependency install or model inference.
- No PostgreSQL connection, schema migration or data write.
- No trading or other side-effecting agent tools.
- Synthetic evaluation fixtures only; real user data requires separate governance approval.
- LLM-based relevance/faithfulness judgement is not run by this implementation. Human-reviewed metrics are separate optional annotations.

## Initial benchmark limitation

The included nine-case dataset is a smoke fixture only. It is not statistically representative and must not be presented as a production quality score. Do not invent universal target percentages. Collect a reviewed baseline on representative, authorised cases and approve versioned tolerances before quality gates may return `PASS` for baseline-dependent metrics.
