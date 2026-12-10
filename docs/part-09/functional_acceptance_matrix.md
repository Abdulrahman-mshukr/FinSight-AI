# Part 09 Functional Acceptance Matrix

| ID | Requirement | Evidence |
|---|---|---|
| P09-AC-01 | All eight named roles are registered: Orchestrator, Research, Analysis, Valuation, Portfolio, Risk, Forecasting and Reporting. | Registry and routing tests |
| P09-AC-02 | Explicit and Arabic/English deterministic routing selects only known specialist agents. | Planning tests |
| P09-AC-03 | LangGraph workflow runs plan → execute → validate → report. | Graph integration tests |
| P09-AC-04 | Every tool has a strict input schema, permission, timeout and output cap. | Tool registry tests |
| P09-AC-05 | External writes, arbitrary SQL, shell and arbitrary Python are denied. | Policy tests |
| P09-AC-06 | Each agent can invoke only its assigned allowlisted tool. | Permission tests |
| P09-AC-07 | Tool traces contain hashes and status but not raw payloads or secrets. | Audit event tests |
| P09-AC-08 | Domain calculations delegate to Parts 04–07 without recalculation. | Adapter contract tests |
| P09-AC-09 | Research returns page-level evidence and does not trigger LLM generation. | RAG adapter tests |
| P09-AC-10 | Failures, blocked tasks and incomplete results remain visible in final status. | Failure-path tests |
| P09-AC-11 | Arabic and English reporting envelopes are supported. | Reporting tests |
| P09-AC-12 | No database, external network, paid API, model load or persistent checkpoint is created. | Static review and runtime evidence |

The regression gate must retain the accepted Part 03–08 baseline. The one superseded Part 03 migration-count assertion remains deselected as documented by Part 08; no prior test is modified.
