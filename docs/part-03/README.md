# Part 03 — Financial Data Engine

## Purpose and completion boundary

Part 03 implements the provider-neutral Financial Data Engine: source-governed connectors, local ingestion, canonical financial facts, provenance, data-quality checks, ingestion-job state, and a PostgreSQL repository writer. The database writer is implemented but deliberately not invoked in this phase. Alembic is generated and inspected offline only; the user's PostgreSQL database remains unchanged until a separate backup/schema review and explicit migration approval.

## Implemented functional areas

### Connector contract

`FinancialDataConnector` defines `fetch`, `parse`, `normalize`, `validate`, and `provenance` responsibilities. Connectors are provider-specific and do not leak provider details into the financial domain. `LocalCsvUploadConnector` and `SecEdgarConnector` implement the initial adapters.

### Source governance and source activation

A connector must load its source card and prove each requested action is explicitly permitted. `synthetic-demo` remains approved only for local testing, archival and normalization. `user-upload-pending` remains blocked until the file owner, origin, rights and permitted actions are documented and approved. `sec-edgar-candidate` remains blocked until source-specific access/storage/use review is completed. The SEC connector performs no request when approval is missing.

The SEC adapter is read-only and supports company submissions and XBRL companyfacts endpoints. It requires an explicit descriptive User-Agent, uses a conservative default request interval (4 requests/second), bounded timeout/retry and Retry-After handling. It maps only a starter set of standard US-GAAP concepts; custom extensions remain unmapped. No API calls are made by tests or by the install runner.

### Windows-safe SEC normalized export paths

SEC normalized CSV exports use `CIK<10-digit-CIK>-<full-csv-sha256>.csv`. The normalized CSV's full SHA-256 remains the content address; the raw SEC response is separately archived and hashed. The filename intentionally avoids repeating the raw-response hash and normalized-file hash together, keeping deep Windows test and temporary paths below the legacy path-length threshold without weakening content verification.

### Company universe, market and period coverage

`config/financial_data/company_universe.json` defines an explicit-selection model:

- United States: issuer selected by explicit CIK; data is limited to available SEC submissions/XBRL facts after source activation.
- Saudi Arabia: issuer selected by the user and represented by source-approved user files; no exchange scraping or market-feed connector.
- Other markets: disabled until a separately reviewed source is registered.
- No wildcard company universe, no automatic expansion, and no claim of full market or complete company coverage.
- Annual and quarterly statements are the default duration periods; instant facts are retained for point-in-time measures. Monthly/other periods are accepted only where the source reports them. Fiscal-year and fiscal-period metadata are preserved; no missing periods are fabricated or forward-filled.
- Market prices are disabled because no provider has passed free storage/display/derived-data/commercial-use rights review.

The exact company allowlist remains empty until the user explicitly selects companies. Coverage is always reported per source, issuer, filing/document, concept and period; the engine makes no completeness guarantee.

### Canonical facts and provenance

The canonical `FinancialFact` preserves company identifier/name, metric, decimal value, currency, unit, scale, instant/duration semantics, period start/end, fiscal year/period, statement type, original concept/label, source version, external record ID, publication/update/collection timestamps, source URI, reported timezone, extraction method, confidence, mapping version, synthetic flag, delayed-price flag and adjustment type.

Reported scale is stored separately; scale conversion is explicit and never inferred. Source values remain traceable and are not silently rounded or rewritten.

### Ingestion, idempotency and job recovery

CSV ingestion is streaming and retains the raw snapshot, SHA-256, staging, processed, quarantine and manifest artifacts. Existing final paths are never overwritten. Completed-manifest replay verifies deterministic paths, source approval metadata, row counts and every artifact hash. JobJournal stores append-only JSONL state events, retry count, checkpoints and errors. HTTP retry is bounded; the source's raw response should be archived only when source approval grants local archival.

### Data quality and reconciliation

The existing row-level validator checks schema, missing values, duplicate headers/natural keys, dates, decimal precision/range, units/currency shape, fiscal metadata, provenance metadata and synthetic marking. Cross-record checks flag period overlap, unit/currency inconsistencies and statistical outliers as warnings (never silent deletion). A configurable balance-sheet equation check compares assets with liabilities plus equity within a caller-supplied tolerance. Row counts must reconcile exactly.

### Database repository (prepared, not run)

`finsight.db.repository.persist_completed_ingestion` verifies the completed manifest, requires `local_database_storage` in both the file registry and the database source row, preserves source lineage, and records rejected rows/issues. It atomically claims a source/file run using the unique `(source_id, file_sha256)` key with PostgreSQL `ON CONFLICT DO NOTHING`. Only an existing `completed` run is returned as `already_persisted`, including its recorded row counts. Existing `running` or `failed` runs raise `RepositoryError`; automatic recovery/retry of an existing database run is deliberately not implemented and requires a separately reviewed recovery procedure. Cross-file financial-fact duplicates continue to use the natural-key conflict-safe insert and are retained in source lineage as rejected duplicates. The writer participates in the caller's transaction and never commits. It must not be called until the Part 03 schema migration and a source's `local_database_storage` approval have been separately reviewed and approved.

The repository claim path is covered by PostgreSQL SQL compilation and scripted-session unit tests. These tests do not establish live PostgreSQL locking/concurrency behavior or a successful end-to-end persistence transaction. No source currently has permission for production database persistence.

Migration `20261201_0002` extends the initial schema with provenance, period semantics, retry/checkpoint/error fields and quality metadata. Its downgrade now checks, before running destructive DDL, that no `financial_facts.currency` values are NULL and no period types fall outside the original `annual`, `quarterly`, and `monthly` set. If either condition is violated, PostgreSQL raises an exception before the downgrade proceeds. Even when these guards pass, the downgrade drops provenance, period, retry and checkpoint fields; therefore it is not a safe operational rollback after these fields contain data. It is included in offline SQL only. No connection or DDL execution is part of this package.

## Key files

- `src/finsight/ingestion/contracts.py` — provider-neutral source and financial-fact contracts.
- `src/finsight/ingestion/connectors/` — local CSV and gated SEC read-only connectors.
- `src/finsight/ingestion/canonical.py` — explicit concept mapping and scale rules.
- `src/finsight/ingestion/quality_rules.py` — cross-record and statement checks.
- `src/finsight/ingestion/jobs.py` — append-only local job journal and state transitions.
- `src/finsight/ingestion/scope.py` — explicit issuer selection and scope guards.
- `src/finsight/db/repository.py` — transaction-scoped PostgreSQL writer (not invoked).
- `config/financial_data/company_universe.json` — markets, coverage and period policy.
- `config/financial_data/sec_concept_map.json` — versioned initial US-GAAP metric map.
- `migrations/versions/20261201_0002_data_lineage_and_persistence.py` — additional DDL, offline validation only.
- `docs/part-03/functional_acceptance_matrix.md` — implementation coverage, tests and explicit approval gates.

## Deferred / approval-gated actions

- Final selection of named pilot companies and exact year ranges (the registry intentionally does not invent a company list).
- Source-rights approval for user-uploaded files and SEC retrieval.
- Any real external SEC request, crawl, or download.
- Any production/database writer invocation or migration execution.
- Cross-source IFRS taxonomy mapping beyond explicitly supported common standard facts; issuer custom taxonomy review.
- Saudi Exchange automated connectors, price data, redistributions, price adjustment feeds.
- Forecasting, valuation, portfolio analytics, and investment recommendations (later parts).

## Acceptance commands

Use the existing `.venv` only. Tests must run with a temporary data root and mocked HTTP transport; they must not make network calls. Validate Alembic heads and SQL offline. Do not connect to PostgreSQL in Part 03 functional implementation verification.
