# Part 08 — Financial RAG System

## Purpose

Part 08 adds a local-first, evidence-grounded retrieval system for financial reports. It preserves source identity, page boundaries, financial table context, chunk lineage, and citation metadata. It does not replace structured financial facts or deterministic calculation engines.

## Current implementation boundary

- Synthetic documents only for the approved internal validation path.
- Real user uploads remain blocked while `user-upload-pending` is pending.
- SEC retrieval remains blocked while `sec-edgar-candidate` is pending.
- Supported inputs: PDF, UTF-8 TXT and UTF-8 Markdown.
- OCR, Word and Excel are out of scope for this package.
- Embedding and chat adapters target the existing local Ollama runtime, but runtime inference is disabled during package installation and automated tests use `httpx.MockTransport`.
- PostgreSQL schema and SQL query templates are prepared; no database connection, migration, seed, or write is performed.

## Architecture

1. Validate extension, signature, size, encoding and SHA-256.
2. Enforce source-registry action permissions before reading a document.
3. Extract page-aware text and PDF tables.
4. Create financial-aware text and table chunks, preserving issuer, period, currency, unit, page and table headers.
5. Mark document text as untrusted and remove instruction-like lines from model context.
6. Generate local embeddings through an HTTP provider adapter.
7. Combine PostgreSQL lexical search and pgvector semantic search with Reciprocal Rank Fusion.
8. Build citations against retrieved chunk identifiers and the exact document hash.
9. Orchestrate indexing, retrieval and grounded answering through `FinancialRagService`; the active index remains in memory.
10. Require structured model output and abstain when citations are invalid or evidence is absent.
11. Evaluate retrieval on synthetic golden cases with precision, recall, mean reciprocal rank and citation accuracy.

## Database

Migration `20261204_0003` adds `documents.documents`, `documents.document_pages`, `documents.document_chunks`, and `documents.chunk_embeddings`. The `VECTOR` column is unbounded during this phase; embedding dimensions are stored as metadata. HNSW/IVFFlat indexes are deferred until bilingual benchmarking approves a stable dimension and profile. The migration references the existing pgvector extension and does not create or update it. It checks that the stored vector length matches the dimensions metadata.

## Test and safety policy

Tests use synthetic fixtures and mocked local HTTP responses. No model weights are loaded, no network requests are made, and no PostgreSQL connection is opened. The migration downgrade is deliberately blocked because dropping retained source evidence would be destructive. Use a separately reviewed backup restore or forward migration for operational rollback.
