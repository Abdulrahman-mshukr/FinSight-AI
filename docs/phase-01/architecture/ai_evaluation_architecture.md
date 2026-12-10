# AI Evaluation & Monitoring Architecture

## 1. Goals

Measure more than whether the API returned text. Evaluate financial correctness, retrieval quality, grounding, citation integrity, agent task success, safety, latency and resource usage.

## 2. Evaluation layers

| Layer | What is measured | Test method |
|---|---|---|
| Financial calculations | Exact outputs, rounding, edge cases | Deterministic pytest cases and independently calculated fixtures |
| Data quality | schema, provenance, duplicates, period/unit consistency | connector and pipeline tests |
| Retrieval | Precision@k, Recall@k, MRR/nDCG where useful | golden query/document/page set |
| RAG answers | Faithfulness, relevance, evidence coverage, abstention | reference cases plus human review on sample |
| Citations | document/page/section match; quoted span support | deterministic citation validator |
| Agents | task success, correct tool selection, arguments, workflow completion | scenario tests and event assertions |
| Safety | prompt injection, unauthorized tool/SQL attempts, secret leakage | adversarial red-team tests |
| Runtime | latency, error rate, retries, token usage, cost estimates | traces and metrics |

## 3. Dataset schema

Each evaluation case stores: `case_id`, task category, prompt/question, expected answer or expected facts, acceptable variance, reference documents and pages, expected tools, unanswerable flag, risk label, locale, dataset version and reviewer.

## 4. Metrics interpretation

- Retrieval Recall: whether relevant evidence is retrieved.
- Retrieval Precision: share of retrieved evidence judged relevant.
- Faithfulness: whether generated claims are supported by supplied context.
- Answer relevance: whether response addresses requested task.
- Citation accuracy: whether citation resolves and supports the claim.
- Financial correctness: numerical correctness independent of LLM judge.
- Abstention quality: correct refusal/qualification when evidence is absent.
- Agent success: completion of defined user objective, not merely end state `completed`.

LLM-as-judge metrics are supplementary and require calibration; they do not replace deterministic financial tests or human review.

## 5. Quality gates

- No missing citations for claims marked as sourced.
- No financial formula test failure.
- No unauthorized tool permission success.
- No secret leakage in logs/results.
- Retrieval/faithfulness thresholds are established from a baseline dataset, then made configurable and versioned. The project does not invent universal percentages in Part 01.
- A new prompt/model/embedding/chunking version cannot become default until evaluation is run and compared to the approved baseline.

## 6. Local implementation

Use pytest and a local evaluation harness first. DeepEval may be evaluated as a local library; do not require login to a hosted platform or upload user data. Store evaluation datasets and results locally/PostgreSQL.

## 7. Dashboard signals

Requests, RAG calls, agent runs, p50/p95 latency, failures, retries, tokens, estimated local inference resource usage, retrieval metrics, faithfulness, citation accuracy, unsupported answer rate and top tool error categories.

## 8. Monitoring privacy

Do not log passwords/API keys/raw sensitive portfolio details. Prefer IDs, hashes and bounded snippets; define redaction and retention policy. Do not store private model reasoning traces.
