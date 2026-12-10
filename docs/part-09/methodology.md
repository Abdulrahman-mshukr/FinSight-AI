# Part 09 Methodology and Contracts

## Task planning

A caller may supply an explicit list of specialist agents. Otherwise V1 uses a fixed English/Arabic keyword router. The router can choose only known agent identifiers and never generates tool names. Unknown requests resolve to `needs_clarification`.

## Tool contract

Every tool declares a unique name, description, Pydantic input model, callable handler, permission, allowed agents, timeout and maximum output bytes. Inputs and outputs must be finite JSON-compatible values. Each call produces an audit event containing tool/agent identity, permission, status, SHA-256 input/output hashes, duration and a bounded error code. Raw inputs and outputs are not copied into audit events.

## State contract

State contains run/request IDs, question, locale, planned agents, structured results, tool events, warnings, errors, start and finish timestamps. It does not contain hidden chain-of-thought or secrets. LangGraph is compiled without a checkpointer; the state exists only for the in-process invocation.

## Failure semantics

- Missing tool or disallowed agent: blocked.
- Invalid payload: blocked.
- Tool handler error or timeout: failed.
- Mixed successful and failed agents: partial.
- No route: needs_clarification.
- No result is described as complete when one or more requested agents failed.

Retries are intentionally omitted in V1. Deterministic computation and local retrieval do not warrant repeating invalid or permission-denied calls. Retry policy may be introduced only for adapters that classify transient failures and prove idempotency.

## Calculation provenance

All financial calculations are delegated to their existing domain engine and preserve the engine's structured output, calculation policy, warnings and provenance. This package does not transform the numeric result or provide investment advice.

## Forecast semantics

The forecasting adapter runs the Part 07 walk-forward evaluator on supplied returns. When no method is given, it selects the model according to the Part 07 backtest result. The output is explicitly labelled as a forecast and carries a non-guarantee disclaimer.

## Localisation

The request locale is explicit (`en-GB` or `ar-SA`). V1 provides deterministic response envelope text in both locales. Numeric calculations and canonical tool outputs remain locale-neutral.
