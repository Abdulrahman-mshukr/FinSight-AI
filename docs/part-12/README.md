# FinSight AI — Part 12: AI Research & Reporting

**Status:** Functional implementation package prepared for staged local execution.  
**Runtime:** Python 3.12; existing FinSight AI dependencies only.  
**Project policy:** Local-first, no paid services, no new dependencies, no external network calls, no database or Docker access.

## Purpose

Part 12 adds an evidence-grounded research and report assembly layer over the approved Parts 03–11. It validates an explicit research request, retrieves evidence only through an explicitly injected Part 08 `FinancialRagService`, validates supplied financial facts and calculations, verifies that each material claim references approved evidence or a known deterministic calculation, and renders a structured report.

The implementation is deterministic. It does not call a language model to invent or translate narrative. Draft text and claims are supplied by a caller or adapted from an existing Part 09 agent run. A future model-backed synthesis path is deliberately not activated by this package and requires separate permission before inference.

## Existing interfaces reused

- Part 08: `FinancialRagService.retrieve`, `RankedChunk`, `FinancialChunk`, `DocumentMetadata`, and `build_citation`.
- Part 09: `AgentRunResponse`, `AgentResult`, and `ReportingAgent.compose`. `Part09AgentAdapter` consumes an existing response and never starts an agent run.
- Part 10: `EvaluationObservation` and `evaluate_case`. `Part10EvaluationAdapter` supplies a transient observation; raw report text is not persisted by the adapter.
- Part 11: `PromptRegistry.verify` and metadata-only `TraceRecorder.span`. No provider, model, prompt execution, release, or model registry mutation is performed.
- Parts 04–07: facts and calculation outputs are supplied as validated inputs; Part 12 does not recalculate them or access databases.

## Scope and governance

The default scope policy is deliberately closed: the company allowlist and source allowlist are empty, synthetic evidence is disabled, and any company/source must be explicitly allowlisted by the caller. This mirrors the current Part 03 governance state. No source registry or company-universe file is edited.

The Part 08 API has no public document lookup method in the approved interface. The compatibility adapter isolates the current `_documents` access in `EvidenceBuilder`; it checks the returned document/source ID and refuses evidence if the metadata catalogue is unavailable. It also carries the retrieved `company_id` into each evidence record. No Part 08 file is changed.

**Important inference gate:** Part 08 `FinancialRagService.retrieve()` invokes its configured query embedding provider. Therefore both `EvidenceBuilder.build()` and `ResearchReportingService.retrieve_evidence()` default to refusing the call. The caller must pass `allow_embedding_inference=True` only after obtaining separate explicit authorisation for local embedding inference. No Part 12 builder or test invokes the real provider. Comparative requests retrieve each explicitly approved company separately and are marked partial when one or more companies have no approved evidence.

Evidence flagged for prompt injection is excluded. Source IDs must be allowlisted. Synthetic documents are accepted only when `allow_synthetic_test_data=True` is explicitly set for a test scope.

Claim validation is reference validation, not semantic entailment. A valid citation proves that the reference belongs to the retrieved set; it does not prove that the quoted text logically entails every word in the claim. Narrative summaries and non-empty sections must link to known claim IDs to avoid a silent `completed` status; unlinked narrative is marked `partial`. Even linked claims require separate semantic verification or reviewer adjudication. Required sections must also be present. Material claims without required evidence/calculation references make the report partial or unsupported rather than being silently accepted.

## Outputs

- JSON: machine-readable report contract.
- Markdown: readable research report.
- HTML: escaped local HTML with `dir="ltr"` for `en-GB` and `dir="rtl"` for `ar-SA`.

PDF and DOCX are intentionally excluded to avoid new rendering libraries. The renderer uses supplied language text; it does not translate narrative. Both locales use the same facts and evidence references.

`ReportArtifactWriter` uses exclusive file creation, refuses to overwrite an existing output, and requires an explicit `project_root`; the resolved output directory must remain beneath that root. In the local project runtime, the caller must pass `D:\FinSight AI` as `project_root` and use a project subdirectory such as `D:\FinSight AI\outputs`.

## Safety boundaries

- No dependency install/update/download.
- No network, cloud, SaaS or paid API.
- No live PostgreSQL connection, query, write or migration.
- No Docker operation.
- No model load, provider health check or generation. Query embedding inference is denied by default and requires `allow_embedding_inference=True` after separate explicit authorisation.
- No automatic Part 09 agent run or tool invocation.
- No source approval, company allowlist, prompt catalogue, model registry or release-state mutation.
- No file deletion or overwrite.
- No new migration, API route, frontend or deployment.

## Test strategy

Part 12 includes deterministic unit and adapter tests using synthetic fixtures, fake RAG service objects, and fake tracing interfaces. It never invokes the real Part 08 embedding provider, Part 09 tools, live database, Docker, Ollama, or an LLM provider during installation tests.

The builder runs the previously accepted Parts 03–11 suite first, then the isolated Part 12 suite and the combined Stage suite. It installs only additive files after successful Stage checks, then runs the same combined suite in Live. The one previously accepted superseded Part 03 migration-count assertion remains deselected exactly once.

See `functional_acceptance_matrix.md`, `architecture.md`, `data_contracts.md`, and `governance_and_security.md` for detailed requirements and gates.
