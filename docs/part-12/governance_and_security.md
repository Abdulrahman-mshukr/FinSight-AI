# Part 12 — Governance and Security

## Fail-closed controls

- Company and source allowlists are empty by default. Every comparison company is checked against the same explicit company allowlist.
- Company-scoped evidence must carry a matching `company_id`; comparative facts must declare a company ID, and evidence must match that fact's company.
- Query embedding through Part 08 retrieval is denied by default and requires explicit `allow_embedding_inference=True` after separate authorisation.
- Synthetic documents are denied unless the caller explicitly enables synthetic test scope.
- Wildcard company IDs and subjects are rejected.
- Prompt-injection-flagged chunks are excluded.
- Retrieved evidence must map to the existing Part 08 document catalogue and an approved source ID.
- Material claims need evidence or deterministic calculation references according to claim type.
- HTML is escaped; report artifacts are created with exclusive file mode; the output directory is resolved and constrained beneath an explicitly supplied project root.
- Non-empty report narrative must link to known claim IDs; otherwise the report is marked `partial`. Missing requested sections and missing evidence for a comparison company also force `partial`.
- Optional Part 11 traces contain only report IDs, type, locale, status and counts; no report text, prompts, private data or hidden reasoning.
- No provider/model is loaded or called by the builder or tests. Runtime RAG retrieval may call the configured query embedder only after the explicit inference opt-in and separate authorisation.

## Human review

Reference integrity does not establish semantic support. Material conclusions require a reviewer or separately approved evaluation process before being treated as investment research. Forecasts must retain their supplied limitations and must not be presented as guarantees or investment recommendations.

## Explicit exclusions

No source registry changes, company-universe changes, database operations, migrations, Docker, network calls, file uploads, external APIs, model downloads, prompt activation, model registration, release approval, trades, or external side effects.
