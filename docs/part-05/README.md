# FinSight AI — Part 05: Valuation & DCF Analysis

## Purpose

Part 05 adds a deterministic, local discounted-cash-flow valuation module. The first release calculates enterprise value and an equity-value bridge from explicitly supplied annual free cash flow to the firm (FCFF), WACC, terminal growth, balance-sheet bridge items and diluted shares. It supports up to ten named scenarios and a 3 × 3 WACC/terminal-growth sensitivity grid for each scenario.

This is a calculation engine, not a forecasting engine and not an investment recommendation. It does not create forecasts, estimate WACC, infer a terminal growth rate, retrieve share prices, or claim that a calculated result is fair value.

## Important boundary with Part 04

Part 04's `free_cash_flow` metric is calculated as operating cash flow less the absolute value of capital expenditure. That metric is useful for operating cash-flow analysis but is not automatically equivalent to unlevered FCFF. Part 05 therefore does **not** silently import or re-label the Part 04 metric as FCFF. The input must identify its cash-flow basis as `FCFF` and provide an explanation of how the forecasts were prepared. Historical data references and preparer assumptions are retained as provenance.

## Methodology

For annual year-end discounting:

- Present value of forecast FCFF = sum of `FCFF_t / (1 + WACC)^t`.
- Terminal FCFF = final explicit FCFF × `(1 + terminal growth rate)`.
- Gordon-growth terminal value = terminal FCFF / `(WACC - terminal growth rate)`.
- Present value of terminal value = terminal value discounted by `(1 + WACC)^N`.
- Enterprise value = present value of explicit FCFF + present value of terminal value.
- Equity value = enterprise value + cash − total debt − preferred equity − non-controlling interest − other claims.
- Value per share = equity value / diluted shares.

WACC must be positive and greater than the terminal growth rate; terminal growth must be greater than −100%. Forecast years must be consecutive annual fiscal years after the valuation year. The year-end convention is explicit; no mid-year convention is implied.

## Precision and units

All monetary inputs for FCFF and the equity bridge must share the declared currency and `monetary_scale` (`units`, `thousands`, `millions`, or `billions`). `share_scale` must match that monetary scale (`shares`, `thousand_shares`, `million_shares`, or `billion_shares`) so the per-share calculation has the declared currency-per-share interpretation. Rates are decimal fractions: `0.10` means 10%, not `10`.

The model uses Python `Decimal`, a 50-significant-digit local context and `ROUND_HALF_EVEN`. Binary floating-point inputs are rejected. Results are emitted as decimal strings; no presentation rounding is applied by the engine.

## Input and provenance

The sample file at `config/valuation/dcf_sample.json` is wholly synthetic and is included only to exercise the model. A production input must contain a valuation identifier, company identifier/name, valuation date, currency and scales, diluted shares, equity bridge, explicit FCFF methodology, scenarios, WACC and terminal growth assumptions, annual forecasts, preparer, explanatory assumption notes and historical data references where applicable.

A scenario forecast contains one FCFF value per annual fiscal year. Negative FCFF values are preserved and generate warnings; they are not silently replaced. Sensitivity cells for invalid WACC/growth combinations are marked `not_computable` rather than fabricated.

## Run locally

From `D:\FinSight AI`, using the existing virtual environment:

```powershell
$env:PYTHONPATH = "D:\FinSight AI\src"
& "D:\FinSight AI\.venv\Scripts\python.exe" -m finsight.valuation --help

& "D:\FinSight AI\.venv\Scripts\python.exe" -m finsight.valuation dcf `
  --root "D:\FinSight AI" `
  --input "config\valuation\dcf_sample.json" `
  --output "data\exports\valuation\synthetic-demo.json"
```

The output directory is created as needed. The output file is created exclusively; an existing file is never overwritten. Use a new output name for each run. The command requires input and output paths to remain inside the project root.

## Tests

```powershell
$env:PYTHONPATH = "D:\FinSight AI\src"
& "D:\FinSight AI\.venv\Scripts\python.exe" -m pytest -q -p no:cacheprovider tests\part03 tests\part04 tests\part05
```

Part 05 adds deterministic model, input-validation, sensitivity, CLI, path-safety, output-exclusivity and Decimal-context regression tests. The implementation uses only the Python standard library at runtime; pytest is used only for tests and must already be present in the existing environment.

## Exclusions

No automatic historical FCFF construction, tax/WACC estimation, beta or cost-of-capital retrieval, terminal exit-multiple method, mid-year convention, FX conversion, public-market price retrieval, PostgreSQL access, migrations, persistence, network access, or external data requests are included. Those functions require later roadmap work or separately approved data and actions.
