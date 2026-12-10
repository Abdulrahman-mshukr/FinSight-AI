# FinSight AI — Part 13: Application Development

## Status

This implementation package provides the local API boundary and the React application source tree. External dependency installation is intentionally deferred until all 14 project parts are complete.

## Included application structure

- FastAPI application factory under `src/finsight/api`.
- Dependency-injected domain-service boundary; no project domain service is imported or constructed at API startup.
- Local-only API routes under `/api/v1`.
- Eight React screens: Dashboard, Financial Analytics, Valuation & DCF, Portfolio, Risk & Forecasting, Financial Research, Reports, and Settings.
- British English (`en-GB`) and formal Arabic (`ar-SA`) user interface with RTL support.
- System-font-only typography; no fonts are downloaded.
- API error envelope, request correlation ID, bounded request bodies, trusted local hosts, no wildcard CORS.
- Tests use synthetic fixtures and fake service adapters only.

## Important runtime limitations

1. Agent execution, RAG retrieval, and report export are disabled by default.
2. Domain endpoints return `503 SERVICE_NOT_CONFIGURED` until explicit application adapters are wired to the already-approved domain services.
3. The dashboard does not open a database or fabricate metrics. It reports that no data source has been connected.
4. This package does not connect to PostgreSQL, Docker, models, embedding providers, SEC, user uploads, or external services.
5. React/Vite build and browser tests cannot run until the deferred dependencies are installed after all 14 parts are complete.

## Backend run command (only if existing environment dependencies are already present)

From `D:\FinSight AI`:

```powershell
.\.venv\Scripts\python.exe -m uvicorn finsight.api.main:app --app-dir src --host 127.0.0.1 --port 8000
```

Starting the server is a separate action and is not performed by the implementation builder.

## Frontend run commands (deferred; do not run yet)

After the final consolidated dependency approval and installation phase:

```powershell
Set-Location 'D:\FinSight AI\frontend'
npm run dev
```

Do not run `npm install` or `npm ci` during Parts 13–14.

## Backend contract tests

When FastAPI, Pydantic and HTTPX are already available in the existing virtual environment:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests\part13 -p 'test_api_contracts.py' -v
```

The builder will skip executable API tests if the existing environment lacks the required libraries; it will not install them.
