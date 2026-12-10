# Part 08 Functional Acceptance Matrix

| Requirement | Implementation | Verification | Boundary |
|---|---|---|---|
| FR-RAG-001 | File type, signature, size, UTF-8 and hash checks | `test_security.py`, pipeline tests | PDF/TXT/MD only; synthetic source only |
| FR-RAG-002 | Page-aware text extraction | `test_parsers.py` | OCR not enabled |
| FR-RAG-003 | Heading-aware chunks and separate table chunks | `test_chunking.py`, `test_tables.py` | Advanced table reconstruction deferred |
| FR-RAG-004 | Provider-neutral Ollama embeddings adapter | `test_embeddings.py` with HTTP mock | No live model inference in implementation run |
| FR-RAG-005 | Metadata filters, lexical and vector retrieval | `test_retrieval.py` | PostgreSQL queries are templates only |
| FR-RAG-006 | Reciprocal Rank Fusion | `test_retrieval.py` | Reranking deferred pending evidence |
| FR-RAG-007 | Document/page/section/chunk/hash citations | `test_citations.py` | Citation resolves to retrieved chunk only |
| FR-RAG-008 | Structured response validation and abstention | `test_answer_generation.py` | No unsupported free-form answer accepted |
| FR-RAG-009 | Prompt-injection detection and context sanitation | `test_security.py`, `test_chunking.py` | Defence-in-depth; not a claim of perfect detection |

## Explicit exclusions

- No source-registry approval changes.
- No real user upload or SEC retrieval.
- No OCR, DOCX or XLSX processing.
- No package, model or font installation.
- No live model inference during package validation.
- No PostgreSQL connection, database read/write, migration execution or seed.
- No external network requests or paid services.
- No vector index until embedding benchmark.

| RAG evaluation | Precision/recall, reciprocal rank, citation accuracy, golden-case harness | `test_evaluation.py` | Synthetic golden cases only |
