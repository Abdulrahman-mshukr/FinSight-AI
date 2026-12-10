# Part 13 Implementation Limitations and Deferred Validation

## Implemented now

- API factory and versioned routes.
- Stable request/response/error contracts.
- Feature gates for agents, RAG, and report export.
- Local host allowlist and request-size guard.
- Dependency-injected domain service registry.
- Pure report rendering to JSON, Markdown, and escaped HTML.
- React/TypeScript source code for all eight approved screens.
- `en-GB` and `ar-SA` locale switch and RTL layout.
- Dependency-free static frontend source checks.

## Deliberately not wired or activated

The current project contracts establish the domain classes and method signatures, but this package does not auto-import or instantiate them. A separate adapter wiring step must bind the existing financial analytics, DCF, portfolio, risk, agent, RAG, reporting, and report-writer services after verifying their precise source module paths and construction requirements.

This avoids accidental database connections, provider/model initialisation, inference, external data retrieval, or file writes.

## Deferred until after Part 14

- Install React, React DOM, React Router, Vite, TypeScript and test libraries.
- Run TypeScript compilation, Vite production build, Vitest and browser accessibility tests.
- Resolve and approve the complete platform-specific lockfile.
- Run full API-to-domain integration tests after the adapter wiring has passed a read-only import/signature audit.
- Any live PostgreSQL connection, migration, Docker operation, model/provider load, RAG inference, agent run, report export, or source ingestion.
