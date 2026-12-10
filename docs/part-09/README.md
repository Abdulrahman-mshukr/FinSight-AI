# Part 09 — Financial AI Agents

## Purpose

Part 09 adds a controlled, local-first multi-agent orchestration layer over the accepted FinSight AI domain engines (Parts 03–08). It does not replace or duplicate their calculations or persistence boundaries.

## Implemented agents

1. Orchestrator — registered deterministic coordinator for task planning, bounded dispatch, validation and completion state.
2. Financial Research — retrieves approved Financial RAG evidence and page-level citations.
3. Financial Analysis — delegates financial facts to Part 04.
4. Valuation — delegates explicit, validated DCF inputs to Part 05.
5. Portfolio — delegates supplied positions and transactions to Part 06.
6. Risk — delegates supplied observations to Part 07.
7. Forecasting — delegates supplied returns to Part 07 walk-forward backtesting and forecasting.
8. Reporting — assembles structured results, citations, calculations, warnings and incomplete status.

## Execution model

- LangGraph provides the workflow state graph.
- Routing is deterministic in V1; no LLM is asked to decide tool permissions or execute code.
- Each specialist calls one explicitly allowlisted tool.
- Tools are limited to read-only retrieval or deterministic computation.
- Engine adapters import the already implemented Part 04–08 components lazily.
- The RAG search tool is registered only when an existing FinancialRagService is explicitly injected.
- The graph has no checkpointer, database session, external network client, or background worker.

## Safety boundaries

No arbitrary SQL, shell, arbitrary Python, external writes, trading actions, dependency installation, model downloads or paid/cloud APIs are provided. Tool traces retain hashes and execution metadata, not raw prompts, secrets or hidden chain-of-thought. Document evidence remains untrusted input and citations are passed through without being upgraded to verified facts.

## Inputs

Requests use `AgentRunRequest` with a question, locale, optional explicit `requested_agents`, and per-agent `agent_inputs`. Each tool receives an input dictionary validated by its domain engine. The orchestrator never invents missing financial inputs.

## Use

```python
from finsight.agents import AgentRunRequest, build_default_service

service = build_default_service(rag_service=None)
request = AgentRunRequest(
    question="Analyse the financial statements",
    locale="en-GB",
    requested_agents=["financial_analysis"],
    agent_inputs={"financial_analysis": {"records": accepted_financial_fact_records}},
)
response = service.run(request)
print(response.model_dump(mode="json"))
```

Inject an already configured in-memory `FinancialRagService` to enable `financial_research`. This adapter retrieves evidence only; model answer generation is not triggered by the agent search tool.

## Operational limitations

- No PostgreSQL access or database checkpointing is used.
- No real external source is fetched.
- Research is unavailable unless an approved RAG service is supplied.
- The risk and forecasting agents require supplied, validated time series.
- The valuation agent requires explicit FCFF forecasts, WACC, terminal growth, equity bridge and share assumptions.
- The portfolio agent requires the complete Part 06 request payload and supplied prices.
- Unsupported or incomplete inputs yield blocked/failed/partial results rather than fabricated conclusions.

## Acceptance

See `functional_acceptance_matrix.md` and `methodology.md`. This package is not formally accepted until the user's Windows environment completes the isolated stage, live regression and independent evidence audit.
