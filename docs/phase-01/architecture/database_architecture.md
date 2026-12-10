# Database Architecture — PostgreSQL + pgvector

## 1. Decision

PostgreSQL هو مستودع البيانات العلائقية التشغيلي والتحليلي الأساسي في MVP. pgvector يضاف داخله للاسترجاع المتجهي، لتجنب قاعدة متجهات منفصلة. لا ClickHouse ولا MongoDB ولا Redis في البداية.

## 2. Logical schemas

يمكن تنظيم الجداول في schemas أو prefixes منطقية:

| المجال | الجداول الأساسية المقترحة |
|---|---|
| `reference` | exchanges, markets, currencies, sectors, companies, securities |
| `market` | price_bars, corporate_actions, dividends, market_indices |
| `financial` | fiscal_periods, statements, statement_line_items, financial_facts, metric_definitions |
| `source` | data_sources, source_runs, source_files, source_records, data_quality_issues |
| `documents` | documents, document_pages, document_chunks, chunk_embeddings |
| `portfolio` | portfolios, portfolio_positions, transactions, cash_flows, benchmarks |
| `ai` | conversations, ai_runs, agent_runs, agent_steps, tool_calls, prompt_versions, model_registry |
| `evaluation` | evaluation_datasets, evaluation_cases, evaluation_runs, evaluation_metrics, evaluation_results |
| `reporting` | reports, report_sections, report_evidence |
| `security` | users, roles, permissions, audit_events |

## 3. Core entity relationships

```mermaid
erDiagram
  COMPANIES ||--o{ SECURITIES : issues
  EXCHANGES ||--o{ SECURITIES : lists
  COMPANIES ||--o{ FINANCIAL_FACTS : reports
  DATA_SOURCES ||--o{ SOURCE_RUNS : provides
  SOURCE_RUNS ||--o{ SOURCE_FILES : captures
  COMPANIES ||--o{ DOCUMENTS : associated_with
  DOCUMENTS ||--o{ DOCUMENT_PAGES : contains
  DOCUMENTS ||--o{ DOCUMENT_CHUNKS : split_into
  DOCUMENT_CHUNKS ||--o{ CHUNK_EMBEDDINGS : embedded_as
  COMPANIES ||--o{ STATEMENTS : publishes
  STATEMENTS ||--o{ STATEMENT_LINE_ITEMS : includes
  PORTFOLIOS ||--o{ PORTFOLIO_POSITIONS : holds
  AI_RUNS ||--o{ AGENT_STEPS : executes
  AI_RUNS ||--o{ TOOL_CALLS : invokes
  EVALUATION_DATASETS ||--o{ EVALUATION_CASES : contains
  EVALUATION_RUNS ||--o{ EVALUATION_RESULTS : records
```

## 4. Data type rules

- Financial amounts: `NUMERIC(p,s)` / Decimal; do not use FLOAT for currency calculations.
- Ratios: NUMERIC with documented precision or calculation at Decimal level.
- Time: store UTC `TIMESTAMPTZ`; preserve source timezone separately where material.
- Currency: ISO 4217 code where available; do not rely on display symbol.
- Unit: explicit unit code (shares, SAR, USD, percent, per-share, thousand, million).
- Periods: distinguish point-in-time from duration periods.
- JSONB: only flexible metadata, not core accounting concepts that need constraints.
- IDs: UUID or stable surrogate key, with provider external IDs in separate columns.

## 5. Financial fact uniqueness

The natural key must distinguish company, concept, period, unit/currency, source filing/version, and dimensions. XBRL facts may have contexts/dimensions that change meaning; store original context and taxonomy tags, do not flatten distinct dimensional facts into one value.

## 6. pgvector strategy

- one embedding model/version per embedding collection initially.
- record model name, model revision, vector dimension, normalization setting, chunking version.
- embeddings are rebuildable derived data; chunks and original docs remain primary.
- dimension is finalized only after Arabic/English benchmark selects the embedding model.
- combine PostgreSQL full-text search with vector search and rank fusion.

## 7. Migrations and backups

- Alembic migrations are version-controlled.
- Never edit production schema manually without migration.
- Backup before schema migrations that alter or transform data.
- Test restore, not just backup creation.
- Raw files and database backups are kept on D: per project storage policy; no silent overwrite.

## 8. Security

Separate database roles for application, migrations and read-only analytics. Parameterized queries only. No agent receives direct unrestricted SQL. Apply row-level restrictions if multi-user portfolios or document permissions are introduced.
