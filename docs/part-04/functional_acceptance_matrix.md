# Part 04 — Financial Analytics Acceptance Matrix

| ID | Acceptance area | Test/evidence | Status before user execution |
|---|---|---|---|
| P04-AC-01 | Part 03 processed JSONL / FinancialFact compatibility | adapter tests and JSONL CLI tests | Implemented; local verification pending |
| P04-AC-02 | Decimal precision and explicit scale application | scale and Decimal tests | Implemented; local verification pending |
| P04-AC-03 | Income statement metrics | margin/gross profit tests | Implemented; local verification pending |
| P04-AC-04 | Balance sheet liquidity and leverage | current/quick/cash/working capital/debt tests | Implemented; local verification pending |
| P04-AC-05 | Cash-flow metrics | FCF, net three-activities flow, CFO/net income tests | Implemented; local verification pending |
| P04-AC-06 | Efficiency and average balances | exact prior-day balance tests | Implemented; local verification pending |
| P04-AC-07 | Annual and quarterly comparison rules | same-fiscal-period YoY tests, YTD exclusion | Implemented; local verification pending |
| P04-AC-08 | Currency, unit, source and synthetic isolation | partition tests | Implemented; local verification pending |
| P04-AC-09 | Zero denominator, missing values and duplicate facts | guarded-result and duplicate tests | Implemented; local verification pending |
| P04-AC-10 | Accounting consistency warnings | balance-sheet reconciliation tests | Implemented; local verification pending |
| P04-AC-11 | No source mutation, database or network use | immutability test, CLI flags and source inspection | Implemented; local verification pending |
| P04-AC-12 | Existing Part 03 regression | run `tests/part03` together with `tests/part04` | Must pass on user's device |

## Completion gate

Part 04 is not accepted until the user's machine passes Python compilation, the combined Part 03 + Part 04 test suite and CLI smoke checks, and the generated report/evidence is reviewed. These are local checks only. Database integration and real data ingestion remain separately gated.
