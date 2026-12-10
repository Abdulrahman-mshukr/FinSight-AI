# Part 08 Architecture

## Modules

- `security.py`: file validation, SHA-256, UTF-8 and prompt-injection screening.
- `governance.py`: mandatory source-registry checks.
- `parsers.py`: PDF/TXT/Markdown extraction with page numbering.
- `table_extraction.py`: table normalization and header-preserving rendering.
- `chunking.py`: deterministic financial-aware chunking.
- `embeddings.py`: Ollama embedding and chat adapters using `httpx`.
- `retrieval.py`: lexical, cosine-vector, metadata-filtered and RRF retrieval; parameterized PostgreSQL SQL templates.
- `citations.py`: exact document/page/hash/chunk citation contract.
- `answer_generation.py`: evidence-only prompt construction, structured output validation and abstention.
- `pipeline.py`: governed, content-addressed local synthetic document ingestion.
- `service.py`: process-local runtime orchestration for indexing, retrieval and grounded answers.
- `db_models.py`: SQLAlchemy metadata for the four `documents` tables.

## Trust boundaries

Document content is untrusted data, never instructions. The application controls permissions outside the model. Source rights are checked before parsing. Real uploads are not enabled by the current registry. The LLM does not execute SQL, shell commands or financial calculations.

## Retrieval flow

Metadata filtering precedes lexical/vector candidate retrieval. PostgreSQL full-text search and pgvector cosine distance are fused with Reciprocal Rank Fusion. Reranking is deferred until evaluation demonstrates measurable improvement.

## Runtime facade

`FinancialRagService` joins governed ingestion, local embedding, metadata-filtered hybrid retrieval and evidence-validated answer generation. Its active index is process-local memory; no PostgreSQL repository is invoked in this package.
