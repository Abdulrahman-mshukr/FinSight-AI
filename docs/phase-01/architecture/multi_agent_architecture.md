# Multi-Agent Architecture

## 1. Orchestration choice

LangGraph is the proposed orchestration framework because the product requires shared state, conditional routes, checkpoints and controlled handoffs. It is not mandatory for every simple task; deterministic Python services remain preferable when an agent is unnecessary.

## 2. Target agents (from product requirements)

| Agent | Responsibility | Allowed tools (examples) |
|---|---|---|
| Financial Research | Search company data and documents; summarize evidence | company_profile, search_documents |
| Financial Data | Analyze statements and ratios | get_financial_statements, calculate_ratios |
| Valuation | DCF and comparable valuation | calculate_dcf, compare_companies |
| Portfolio | Returns, allocation, performance | portfolio_summary, calculate_returns |
| Risk | Risk statistics and scenarios | calculate_risk_metrics, stress_test |
| Forecasting | Run and compare validated forecasts | run_forecast, evaluate_forecast |
| Reporting | Assemble citations, assumptions and limits | build_report |
| Orchestrator | Classify task, plan, dispatch, validate and compose | route_task, request_human_approval |

## 3. MVP rollout

First build and test only Research, Financial Analysis and Reporting capabilities plus the Orchestrator. Add Valuation agent after DCF tools are validated; Portfolio/Risk/Forecasting agents only after corresponding engines and datasets exist. This avoids agents calling unimplemented tools.

## 4. Shared state schema (conceptual)

- `run_id`, `request_id`, `user_id` (when authenticated)
- `objective`, `locale`, `company_ids`, `period_range`
- `task_plan`, `current_node`, `pending_tasks`
- `evidence[]` with source/citation fields
- `calculation_results[]` with formula/version/input references
- `tool_events[]` with tool/input hash/output summary/status
- `warnings[]`, `errors[]`, `approval_required`
- `model_id`, `prompt_version`, `retrieval_config_version`
- `started_at`, `finished_at`, `status`

Do not store hidden chain-of-thought. Store structured plans, tool calls, decisions needed for audit, errors and user-visible rationale.

## 5. Execution policies

- Orchestrator decomposes task into typed subtasks.
- Independent read-only evidence tasks may run in parallel with bounded concurrency.
- Dependent calculations run after required validated inputs are available.
- Retry only transient errors; do not retry invalid schema/permission failures blindly.
- Every tool has input schema, output schema, timeout, max result size and permission.
- No free-form SQL, shell command or arbitrary Python tool exposed to agent.
- Every calculation result is immutable in a run and associated with engine version.
- Human approval is required before any external action with side effects; MVP has no trading actions.

## 6. Failure handling

- State checkpoint before long steps.
- bounded retry with exponential backoff for transient errors.
- graceful timeout and cancellation.
- partial results marked incomplete, never falsely complete.
- capture error code, node, tool and run ID; redact secrets.

## 7. Evaluation

Test each agent separately with fixed tool outputs before integrating. Then test graph routing, state mutation, retries, parallel branches, tool permission denial, prompt injection, incomplete data and human-approval gates.
