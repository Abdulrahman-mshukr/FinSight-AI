# Part 05 Functional Acceptance Matrix

| ID | Requirement | Implementation evidence | Status |
|---|---|---|---|
| P05-01 | DCF accepts schema-versioned input with company identity and valuation date | models.py and input tests | Implemented |
| P05-02 | FCFF cash-flow basis must be explicit | methodology validation | Implemented |
| P05-03 | Supports 1–10 named scenarios | scenario parser and engine tests | Implemented |
| P05-04 | Forecast fiscal years are annual, consecutive and after valuation year | model validation tests | Implemented |
| P05-05 | WACC and terminal growth constraints are enforced | model validation tests | Implemented |
| P05-06 | Discounted explicit FCFF and Gordon-growth terminal value | engine tests | Implemented |
| P05-07 | Enterprise-to-equity bridge includes cash, debt and other claims | engine tests | Implemented |
| P05-08 | Diluted shares and monetary/share scale alignment are validated | model tests | Implemented |
| P05-09 | 3 × 3 WACC/terminal-growth sensitivity per scenario | engine tests | Implemented |
| P05-10 | Negative FCFF and negative equity value remain visible with warnings | engine tests | Implemented |
| P05-11 | Decimal precision and rounding are deterministic | ambient-context regression test | Implemented |
| P05-12 | CLI path boundaries and exclusive output creation | CLI/IO tests | Implemented |
| P05-13 | Provenance and input SHA256 are retained | IO/CLI tests | Implemented |
| P05-14 | English and formal Arabic documentation is supplied | docs/part-05 | Implemented |
| P05-15 | No dependencies, network, database, migration or persistence activation | standard-library-only design | By design / not invoked |

## Gated scope

Automatic FCFF construction from historical statements, WACC estimation, FX and market-price sourcing, mid-year convention, exit-multiple terminal value, database persistence and external-source retrieval are not part of this release.
