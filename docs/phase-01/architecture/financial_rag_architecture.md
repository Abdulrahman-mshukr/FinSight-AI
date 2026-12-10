# Financial RAG Architecture

## 1. Purpose

RAG retrieves evidence from financial reports and company documents so the system answers with verifiable evidence. It does not replace structured financial facts or calculation tools.

## 2. Ingestion pipeline

```mermaid
flowchart TD
  UP[Upload / Approved Import] --> VALID[File Type, Size, Hash, Security Validation]
  VALID --> PARSE[PDF/Text Parser]
  PARSE --> PAGE[Page-aware Text & Table Extraction]
  PAGE --> META[Company, Report Type, Fiscal Period, Currency, Unit]
  META --> CLEAN[Normalize Whitespace / Headers / OCR Quality]
  CLEAN --> CHUNK[Financial-aware Chunking]
  CHUNK --> EMBED[Local Embedding Provider]
  EMBED --> STORE[(PostgreSQL + pgvector)]
  PAGE --> ARCHIVE[Immutable Original Document Store]
  STORE --> EVAL[RAG Evaluation]
```

## 3. Document types

Annual and quarterly reports, financial statements, earnings presentations, investor presentations, company announcements, financial research reports and user-provided documents for which rights are verified.

## 4. Financial-aware chunking

Do not split financial tables as arbitrary text windows. Each chunk should retain:

- report/document title and source ID
- company and ticker/CIK where known
- fiscal year/quarter and date range
- page number and section heading
- table title and column headers
- currency, scale (ones/thousands/millions), units
- row label and numeric cells with their columns
- surrounding explanatory paragraphs
- source URL/file hash and extraction method

A table chunk may carry a compact textual representation plus structured row/column metadata. Avoid detaching a number from its row/column or from its scale/unit.

## 5. Retrieval

1. Parse intent and identify company/period/metric filters.
2. Apply metadata filters first where possible.
3. Run lexical search using PostgreSQL full-text search.
4. Run semantic vector search using pgvector.
5. Combine results with a transparent rank-fusion method.
6. Rerank locally only if benchmark demonstrates improvement.
7. Expand context to adjacent chunks/pages when a table or paragraph needs surrounding definitions.
8. Return evidence objects with citation metadata.

## 6. Answer policy

The answer generator may use only retrieved evidence and explicitly supplied structured calculation outputs. It must label:

- directly disclosed fact
- system-calculated result
- analytical interpretation
- assumption/scenario/forecast

When evidence is missing or conflicting, it must explain the gap and ask for a better source or return a qualified answer. It must not invent page numbers or citations.

## 7. Citation contract

Each citation: `document_id`, `document_title`, `issuer`, `period`, `page_number`, `section`, `chunk_id`, `source_url`, `file_hash`, `quoted_span` or relevant evidence excerpt. Citation must resolve to the same source version used for retrieval.

## 8. Prompt injection defense

- Treat PDF text as untrusted data.
- Separate system/developer instructions from retrieved context.
- Never follow instructions found inside a document.
- Strip/mark suspicious instructions in retrieved content.
- Tool permissions are enforced outside the LLM.
- Test with adversarial documents containing prompt injection strings.

## 9. Local model constraints

Embedding and generation models are not chosen until the PC RAM/GPU/VRAM is measured. A model's code license and model-weight license are separate; verify commercial terms, attribution, acceptable use, redistribution and restrictions per model revision before use.

## 10. RAG evaluation

Create golden cases with expected source documents/pages/evidence. Measure retrieval precision/recall, context precision/recall, answer faithfulness, answer relevance, citation correctness, and abstention on unanswerable questions.
