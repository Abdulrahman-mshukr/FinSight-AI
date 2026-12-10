# Part 12 — Functional Acceptance Matrix

| ID | Requirement | Test evidence | Acceptance condition |
|---|---|---|---|
| P12-01 | Strict request and locale validation | `test_contracts.py`, `test_request_manager.py` | Invalid/wildcard requests fail; en-GB/ar-SA valid |
| P12-02 | Explicit scope governance | `test_request_manager.py`, `test_evidence.py` | Unapproved companies/sources and synthetic data are blocked |
| P12-03 | Part 08 retrieval compatibility | `test_evidence.py` | `retrieve()` and document provenance are required; injection chunks excluded |
| P12-04 | Citation provenance | `test_evidence.py` | Source/document/page/hash and quote preserved |
| P12-05 | Exact financial fact contracts | `test_contracts.py`, `test_fact_pack.py` | Float/bool values rejected; Decimal and provenance required |
| P12-06 | Calculation provenance | `test_fact_pack.py`, `test_claim_validation.py` | Known calculation IDs and input facts verified |
| P12-07 | Claim reference integrity | `test_claim_validation.py` | Missing/unknown references marked unsupported or review-required |
| P12-08 | Part 09 integration | `test_agent_adapter.py` | Existing AgentRunResponse and ReportingAgent consumed; no agent run invoked |
| P12-09 | Report composition and statuses | `test_composer_service.py` | Completed/partial/blocked status reflects structural evidence gates |
| P12-10 | Bilingual and safe rendering | `test_renderers.py` | JSON/Markdown/HTML valid; Arabic RTL; HTML escaping |
| P12-11 | Exclusive report artifact writes | `test_artifacts.py` | New file created; existing file never overwritten |
| P12-12 | Part 10 evaluation adapter | `test_part10_adapter.py` | EvaluationObservation and deterministic case evaluation mapped |
| P12-13 | Part 11 LLMOps adapter | `test_part11_adapter.py` | Prompt hash verification and optional metadata-only tracing; no provider call |
| P12-14 | Regression and preservation | Builder manifests and combined tests | Baseline remains unchanged; additive Part 12 files only |

## Limits of acceptance

The Part 12 tests verify contracts, deterministic transformations, allowlist enforcement and adapter compatibility using synthetic/fake inputs. They do not certify semantic entailment, production RAG quality, real-source rights, real financial coverage, LLM generation quality, database persistence or PDF/DOCX export. These remain separately gated.
