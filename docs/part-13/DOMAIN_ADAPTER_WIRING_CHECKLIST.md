# Part 13 — Domain Adapter Wiring Checklist

This checklist is intentionally separate from HTTP route construction. The API starts without constructing any of the following services.

## Financial analytics

- Existing contract: `FinancialAnalyticsEngine.analyze(records: Iterable[Any])`.
- Adapt HTTP `records[]` objects into the approved `FinancialFactRecord` contract.
- Preserve Decimal values as decimal strings at the HTTP boundary and convert only inside the adapter.
- Reject records not matching the domain contract; do not infer issuer/source approval.
- Use synthetic fixtures only in tests.

## Valuation and DCF

- Existing contract: `DCFValuationEngine.calculate(request, input_sha256=None)`.
- Adapt the HTTP `valuation` object into the existing `DCFValuationRequest`.
- Preserve the request's company, date, currency, monetary scale, share scale, scenarios, terminal-value method, discounting convention, and provenance fields.
- Do not supply invented assumptions or company facts.

## Portfolio

- Existing contract: `PortfolioAnalyticsEngine.analyze(request, input_sha256=None)`.
- Adapt the HTTP `portfolio` object into the existing `PortfolioRequest`.
- Keep the request self-contained and synthetic in automated tests.
- Do not retrieve market prices or connect to data sources implicitly.

## Risk and forecasting

- Existing contract: the risk engine `analyze(request)` with the existing `RiskAnalysisRequest`.
- Adapt observations, confidence levels, forecast horizon, backtest fraction, and VaR lookback without changing domain defaults.
- Do not use live market feeds.

## Agents

- Existing contract: `FinancialAgentService.run(AgentRunRequest)`.
- Keep `agent_runs_enabled=False` by default.
- An enabled adapter must continue to enforce existing deterministic tool policies, task limits, timeout limits, and prohibition of external writes, arbitrary SQL/shell/Python, and trading.
- Do not create persistent checkpoints or run agents during startup.

## RAG

- Existing contract: `FinancialRagService.retrieve(query, metadata_filters)` and `ask(...)`.
- Keep `rag_retrieval_enabled=False` by default.
- Do not create or load embedding/chat providers during API startup.
- Preserve the current source registry: synthetic-demo only for internal testing; user-upload-pending and sec-edgar-candidate remain pending.
- Do not bypass company/source allowlists or enable embedding inference without separate approval.

## Research reporting

- Existing contracts include `ResearchReportingService.validate_request`, `retrieve_evidence`, `build_fact_pack`, `create_report`, plus deterministic `render_report`.
- Composition must receive explicit evidence bundle, fact pack and draft. It must not implicitly call RAG or agents.
- Keep company-universe and source approvals unchanged.

## Report export

- Existing contract: `ReportArtifactWriter.write(report, output_directory, format)`.
- Keep `report_export_enabled=False` by default.
- The eventual adapter must resolve output under one configured project-owned output directory, reject traversal and absolute paths, use exclusive creation, and never overwrite existing reports.
- Export must remain a separately approved write operation.

## Wiring acceptance criteria

- Exact module paths and constructors are proven from source AST/read-only inspection before import.
- No module import may connect to PostgreSQL, start Docker, load a model/provider, retrieve external evidence, or run an agent.
- Each adapter has a fake-based contract test and a synthetic fixture test.
- Service adapters are injected into `APIServiceRegistry`; no import-time singleton construction.
- Sensitive capabilities remain disabled unless separately enabled in code/config under an explicit approval.
