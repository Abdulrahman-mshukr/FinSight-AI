# Part 12 — Methodology

1. Accept a typed request and validate it against an explicit allowlist.
2. Retrieve ranked excerpts only when the caller explicitly invokes the Part 08 retrieval adapter and passes `allow_embedding_inference=True` after separate authorisation for the local query embedder.
3. Reject source/provenance gaps and exclude injection-flagged chunks.
4. Build an evidence bundle containing content hash, source, document, page and quote.
5. Validate exact financial facts and calculation records supplied by the approved domain engines.
6. Validate claim references using claim-type-specific rules.
7. Assemble the report deterministically from caller-provided narrative and structured facts.
8. Render JSON, Markdown or escaped HTML in the requested locale/direction.
9. Optionally create a metadata-only Part 11 trace and a Part 10 evaluation observation.
10. Require narrative claim-ID links and requested section completeness before a report can be marked completed.
11. Leave human semantic review and final report approval to the governed workflow.

No model inference or provider call is part of this methodology.
