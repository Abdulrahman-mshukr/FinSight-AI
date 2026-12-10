# Part 07 — Functional Acceptance Matrix

| ID | Requirement | Evidence / test area | Acceptance boundary |
|---|---|---|---|
| P07-01 | Strict schema and input validation | `test_models.py` | Dated, increasing, positive decimal-string observations; minimum 40. |
| P07-02 | Simple periodic return calculation | `engine.py` | Derived only from supplied single series. |
| P07-03 | Historical VaR at selected confidence levels | `test_risk_engine.py` | Empirical linear quantile. |
| P07-04 | Historical CVaR | `test_risk_engine.py` | Mean of the empirical tail at/below VaR quantile. |
| P07-05 | Parametric normal VaR/CVaR | `test_risk_engine.py` | Separate normal-distribution estimates. |
| P07-06 | Period and annualised volatility | `test_risk_engine.py` | Frequency factors 252/52/12. |
| P07-07 | Maximum drawdown and recovery | `test_risk_engine.py` | Peak/trough/recovery dates retained. |
| P07-08 | Rolling historical VaR exceedance test | `test_risk_engine.py` | Descriptive; minimum data gate; no formal Kupiec claim. |
| P07-09 | Forecast baselines and linear AR | `test_forecasting.py` | Three deterministic candidates. |
| P07-10 | Chronological walk-forward model evaluation | `test_forecasting.py` | Expanding window; no random leakage. |
| P07-11 | Forecast horizon and model selection | `test_forecasting.py` | 1–20 periods; lowest MAE selection. |
| P07-12 | Provenance SHA-256 | `test_io_cli.py` | Hash of exact input bytes. |
| P07-13 | Project path containment | `test_io_cli.py` | Input/output must remain inside root. |
| P07-14 | Exclusive output writes | `test_io_cli.py` | Existing output is never overwritten. |
| P07-15 | CLI entry point | `test_io_cli.py` | `python -m finsight.risk`. |
| P07-16 | Synthetic provenance and no external dependencies | Smoke test/report | No database, network, broker or market-data access. |
| P07-17 | Part 06 integration boundary | README / report | Requires explicit flow-adjusted NAV or total-return index; no history inferred from a point-in-time Part 06 snapshot. |

Formal acceptance requires the staged and live suites to pass on the user's workstation, evidence review, and explicit owner sign-off.
