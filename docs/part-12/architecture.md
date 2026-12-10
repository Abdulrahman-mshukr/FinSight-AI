# Part 12 — Architecture

## High-level flow

`ResearchRequestManager` → `EvidenceBuilder` → `FactPackBuilder` → `ClaimValidator` → `ReportComposer` → `renderers` / `ReportArtifactWriter`.

Optional adapters consume existing outputs only:

- `Part09AgentAdapter`: adapts an existing `AgentRunResponse` and the existing `ReportingAgent`; it does not invoke `FinancialAgentService.run`.
- `Part10EvaluationAdapter`: maps a report to `EvaluationObservation` and can call the existing deterministic `evaluate_case` contract.
- `Part11LLMOpsAdapter`: holds model/prompt/graph identifiers as metadata, verifies prompt file hashes through `PromptRegistry.verify`, and optionally writes a metadata-only span through the injected `TraceRecorder`.

## Design principles

1. No duplicated Research or Reporting agent is created.
2. No calculation is performed by narrative code. Facts/calculation records are supplied by the caller and retain engine/method/hash provenance.
3. Evidence retrieval is explicit. `retrieve_evidence` calls `FinancialRagService.retrieve`; because the existing RAG provider may embed the query, callers must separately authorise any real retrieval/inference. Builder tests use a fake retrieval object.
4. No model-backed synthesis is invoked. The composer assembles caller-provided text and validated structured data deterministically.
5. Unsupported material claims never become supported through wording alone.
6. The default company/source allowlists are empty and synthetic data is disabled.
7. Report writes are local and exclusive; a pre-existing target file is never overwritten.

## Part 08 compatibility boundary

The currently approved Part 08 service publicly exposes `retrieve()` but not document lookup. Existing Part 09 accesses its `_documents` catalogue to enrich citations. Part 12 isolates the same compatibility dependency inside `EvidenceBuilder`; if the catalogue changes or is absent, the operation fails closed. No Part 08 source is modified.

## Report lifecycle

A request is validated against explicit company scope. Approved evidence is retrieved and bound to source/document/page/hash. Supplied financial facts are validated using exact `Decimal` values and evidence or calculation references. Claims are checked for valid evidence/calculation IDs. The final report becomes:

- `completed`: no material validation gaps and approved evidence is present.
- `partial`: missing evidence, unsupported material claims or review-required non-material claims exist.
- `blocked`: no approved evidence, facts or claims are available to support a report.

These statuses describe structural and provenance checks. They do not certify semantic entailment or investment suitability.

## Output formats

JSON, Markdown and HTML only. HTML content is escaped. Arabic HTML declares `lang="ar"` and `dir="rtl"`; English declares `lang="en-GB"` and `dir="ltr"`. No PDF/DOCX library is introduced.
