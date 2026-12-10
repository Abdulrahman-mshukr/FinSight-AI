# Part 03 — Functional Implementation and Acceptance Matrix

**Project:** FinSight AI  
**Implementation scope:** Provider-neutral ingestion and source governance, tested with local synthetic fixtures and mocked HTTP.  
**Database status:** Prepared for review; no live database connection or migration is part of this implementation batch.

## Acceptance matrix

| Requirement area | Implemented behavior | Verification | Gate / limitation |
|---|---|---|---|
| Provider-neutral connector contract | Fetch, parse, normalize, validate and provenance contract with local CSV and SEC adapters | Mock-transport connector tests and factory tests | New providers require an individually reviewed adapter and source card |
| Source rights and action permissions | Per-source `rights_status` and explicit `permitted_actions`; each connector checks requested actions | Pending/rejected source tests; approval-gated connector tests | User-upload and SEC sources remain pending; no approval is inferred |
| Company universe | Explicit issuer selection; rejects wildcards and automatic universe expansion | Scope tests and CLI tests | Selected company list intentionally empty pending user decision |
| Market/source restrictions | SEC candidate and Saudi user-supplied CSV policy; other markets and price feeds disabled | Config and scope tests | No exchange scraping, price API or complete-market claim |
| SEC submissions/XBRL | Read-only submissions/companyfacts client; standard US-GAAP starter mapping; preserves CIK, accession, filing metadata, periods, unit, source URL and raw bytes | Mock HTTP tests using `httpx.MockTransport`; parsing tests | SEC source remains pending; no live SEC requests performed |
| HTTP reliability | Explicit User-Agent, 4 requests/sec default pacing, bounded timeout/retries, Retry-After support, response-size bound | Mock retry/rate-limit tests | Real-world behavior still requires approval and a separately authorized live smoke test |
| Immutable source evidence | Content-addressed raw response archive with SHA-256 and manifest | Archive idempotency/integrity tests | Only runs when source approval includes local archival |
| Canonical financial facts | Decimal values, instant/duration, fiscal metadata, original concepts, scale, unit/currency, source version and provenance | Contract, mapping and SEC parsing tests | Starter US-GAAP mapping only; issuer extensions and broad IFRS mapping require separate review |
| CSV ingestion | Streaming rows, raw snapshot, staging, processed, quarantine and manifest; exclusive creation and replay integrity checks | Pipeline tests for accepted/rejected rows, duplicates, tampering, collisions and partial promotion | Local filesystem pipeline only; no production DB write |
| Financial validation | Exact `NUMERIC(28,8)` constraints, period/currency/unit checks, warning-only outliers, coverage gaps, balance-sheet consistency | Quality and quality-rule tests | Currency check verifies three-letter shape, not an authoritative ISO catalogue |
| Job lifecycle and recovery | Queued/running/failed/completed/blocked transitions; retry counts, checkpoints, error context and append-only SHA-256 event chain | Job state, retry and journal tamper tests | Local journal is not a substitute for durable DB checkpoints until migration/repository is approved |
| PostgreSQL repository | Transaction-scoped writer; source/file run is atomically claimed on `(source_id, file_sha256)`; only completed prior runs are idempotent success; running/failed prior runs fail closed; natural-key fact insert is conflict-safe | Scripted-session claim tests, PostgreSQL SQL compilation, source-approval guard tests | Writer is not invoked; live PostgreSQL locking, concurrency and end-to-end persistence remain unverified; failed-run recovery is not implemented; no approved source currently has `local_database_storage` |
| Schema evolution | Initial schema plus provenance/job extension revision; offline-only DDL | Alembic heads, migration tests and offline SQL audit | Migrations `20261201_0001` and `20261201_0002` are not executed |

## Source activation state

- `synthetic-demo`: approved for local test ingestion, local archive and local normalization only.
- `user-upload-pending`: pending; no ingestion, archive or normalization permission until a file-specific review is completed.
- `sec-edgar-candidate`: pending; no external HTTP request, raw archive or normalization permission until source-specific review is completed.

## Explicit exclusions

- No live SEC or other external API request in automated tests or this implementation runner.
- No Saudi Exchange crawler, market feed, real-time/historical price data, broker feed or redistribution workflow.
- No guessed company allowlist, CIK list, missing-period imputation, forward-fill or interpolation.
- No PDF/report extraction in this part; document parsing remains assigned to a later part.
- No PostgreSQL connection, schema migration, database seed, repository call or existing-data modification.
- No package installation, dependency download, model download or paid service.

## Persistence and downgrade boundary

The database writer's idempotency claim is atomic on the unique source/file key. A previously completed run is returned with its stored counts. A previously running or failed run is not treated as completed and raises an error; automatic recovery of such runs is intentionally outside Part 03. The scripted-session tests verify decision logic and SQL compilation only, not live transaction isolation, locking or PostgreSQL concurrency.

The `20261201_0002` downgrade preflights the legacy `currency NOT NULL` and legacy period-type constraints before any destructive DDL. Passing the guard does not make downgrade lossless: provenance, period, retry and checkpoint columns are still dropped. Operational rollback after migration/data entry must use a separately verified backup restore or a reviewed forward-fix, never an assumed-safe downgrade.

## Completion gate

Part 03 functional implementation may be accepted after the target machine passes the bundled automated suite, Python compilation, single Alembic-head check and offline SQL audit. Live data access, source approval and PostgreSQL migration remain separate approval gates and do not become enabled by passing these tests.
