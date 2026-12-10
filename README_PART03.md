# FinSight AI — Part 03: Data Sources and Ingestion Foundation

This package adds a locally testable foundation for financial data-source governance, CSV ingestion, data-quality checks, SQLAlchemy metadata, and an initial Alembic migration.

## Safety boundaries

- No package, model, tool, font, or external component is downloaded or installed.
- The installation runner tests the package in an isolated staging folder before copying any project files.
- The runner never connects to PostgreSQL and never executes a database migration.
- The Alembic migration is validated in offline SQL-generation mode only.
- Files are copied only when their destination does not already exist. Any collision aborts the copy phase before copying begins.
- No existing project file, source CSV, PostgreSQL object, Docker volume, or model is overwritten or deleted.
- Synthetic demonstration records are generated only inside isolated test directories.

## What is included

- `src/finsight/ingestion`: source registry validation, quality checks, and safe/idempotent CSV ingestion.
- `src/finsight/db/models.py`: SQLAlchemy metadata with explicit `source` and `financial` table schemas and fully qualified foreign keys.
- `migrations`: initial PostgreSQL Alembic migration and offline/online environment configuration.
- `config/financial_data/source_registry.json`: synthetic source approved for internal testing; external candidates remain pending.
- `tests/part03`: isolated tests for validation, pipeline idempotency, SQLAlchemy schema relationships, and model DDL compilation.
- `docs/part-03`: scope, operating boundaries, and source-approval template.

## Requirements already expected on the workstation

Use the existing `D:\FinSight AI\.venv\Scripts\python.exe`. The runner checks for Python 3.12, SQLAlchemy, Alembic, and pytest. It does not install missing dependencies. If a dependency is absent, the runner stops and reports it.

## Installation and preflight

Run the supplied `FinSight_AI_Part03_InstallAndTest.ps1` from PowerShell 5.1, passing the downloaded ZIP path. The runner performs these steps:

1. Confirm project root and existing virtual environment.
2. Extract to a new, timestamped folder beneath `D:\FinSight AI\backups`.
3. Verify the package's SHA-256 manifest.
4. Run tests with a fresh pytest temporary directory under the same staging folder.
5. Run `alembic heads` and `alembic upgrade --sql head` in offline mode.
6. Validate that generated SQL contains both schemas, all six tables, and expected foreign-key references.
7. Check every destination path for collisions before copying any package file.
8. Copy only new files and verify their SHA-256 hashes.
9. Save test logs and the generated migration SQL in the timestamped preflight folder.

A successful installation does **not** create tables in PostgreSQL. Database backup, migration review, and an explicitly approved migration will be a separate step.

## Manual usage after installation

Set the package path for the current PowerShell session:

```powershell
$env:PYTHONPATH = 'D:\FinSight AI\src'
$Python = 'D:\FinSight AI\.venv\Scripts\python.exe'
& $Python -m finsight.cli --help
```

The synthetic source is a test-only source. The ingestion command requires an explicitly approved source in `config/financial_data/source_registry.json` and a CSV matching the documented schema. Pending external source entries are rejected.

CSV columns (exact names):

`company_id,company_name,period_end,period_type,metric_name,metric_value,currency,unit,source_id,source_version`

No real company or market data is bundled with this package.
