# Part 08 Methodology

## Chunking

Paragraphs and headings form text chunks with bounded overlap. Financial tables are preserved as separate chunks, repeating the table title, column headers and available currency/unit. Every chunk retains source hash, document ID, page, section, issuer, fiscal year/period, currency, unit, language, synthetic marker, and chunking version.

## Embeddings

The existing local `qwen3-embedding:0.6b` tag is the initial candidate. Its locally observed vector length is 1024, but this is not an approved database dimension. A bilingual golden set must measure retrieval quality and memory/time before an embedding collection and vector index are finalized.

## Retrieval

Lexical search is PostgreSQL full-text search with the `simple` configuration. Semantic search uses pgvector cosine distance. Metadata filters are applied before ranking. Reciprocal Rank Fusion merges rankings transparently. Local reranking is not enabled.

## Answer validation

Model output must be JSON with an answer, classification, cited retrieved chunk IDs and an abstention flag. Unknown, duplicate, absent or unresolvable citations force abstention. Financial calculations must come from deterministic supplied outputs rather than free-form model arithmetic.

## Evaluation

The package tests parser integrity, deterministic chunk IDs, table context, metadata filters, vector dimensions, RRF, citation integrity, prompt-injection handling, governance and immutable artifact replay. Real-model quality, Arabic/English retrieval benchmarks and PostgreSQL runtime performance remain future approval gates.

## Retrieval evaluation

The local golden-case harness reports precision, recall, mean reciprocal rank and citation accuracy. The checked-in cases are synthetic placeholders; they are not evidence of real-world Arabic/English retrieval performance.
