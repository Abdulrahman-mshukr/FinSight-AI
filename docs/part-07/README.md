# FinSight AI — Part 07: Risk Management & Forecasting

## Scope

Part 07 adds a local, deterministic risk and statistical-forecasting module for one supplied financial time series. It calculates historical and normal-parametric VaR/CVaR, periodic and annualised volatility, maximum drawdown, rolling historical VaR exceedances, and short-horizon forecasts selected from three simple methods using chronological walk-forward backtesting.

## Input boundary

The input is a JSON document conforming to `config/risk/risk_input.schema.json`. It must contain at least 40 strictly increasing dated observations. Each observation `value` is a positive decimal string. Supported series kinds are:

- `PORTFOLIO_NAV`: a flow-adjusted portfolio net-asset-value series. Deposits and withdrawals must already be neutralised in the NAV series; raw account balances with external flows are not a valid return series.
- `TOTAL_RETURN_INDEX`: a total-return index for an instrument or benchmark. The series must already include applicable cash distributions and corporate-action adjustments. Unadjusted closing prices can understate returns and misstate risk.

Daily, weekly and monthly sampling are supported, with annualisation factors 252, 52 and 12 respectively. Sampling frequency must match the supplied data. The engine does not infer missing observations or resample data.

## Risk methodology

Returns are simple period returns. Historical VaR is the negative empirical lower-tail quantile using NumPy's linear quantile method. Historical CVaR is the negative average of returns at or below that quantile. Parametric VaR/CVaR assume normally distributed returns and are reported separately from historical estimates. Amounts multiply each per-period risk fraction by the latest supplied series value; a negative VaR can occur when the estimated lower-tail quantile is a gain.

Volatility is the sample standard deviation (ddof=1); annualised volatility is period volatility multiplied by the square root of the annualisation factor. Maximum drawdown is calculated from the running peak of the supplied NAV/index series and reports peak, trough and recovery dates when available.

A rolling 95% historical VaR backtest uses only the preceding lookback window for each tested observation. It reports exceedance counts/rates and is explicitly descriptive; it is not a formal Kupiec coverage test.

## Forecasting and backtesting

One-period returns are forecast with three candidates: zero-return, historical-mean and a five-lag linear autoregression fitted by NumPy least squares. An expanding-window, one-step-ahead backtest compares MAE, RMSE and directional accuracy. The candidate with the lowest MAE is selected (RMSE and method name break ties), then refitted on all supplied returns for the requested 1–20 step horizon. Forecast values are mechanical estimates, not prediction guarantees. No confidence interval is claimed.

## Run locally

From `D:\FinSight AI`, using the existing virtual environment and without installing anything:

```powershell
$env:PYTHONPATH = "D:\FinSight AI\src"
& "D:\FinSight AI\.venv\Scripts\python.exe" -m finsight.risk --help
& "D:\FinSight AI\.venv\Scripts\python.exe" -m finsight.risk analyze `
  --root "D:\FinSight AI" `
  --input "config\risk\risk_sample.json" `
  --output "temp\risk-sample-report.json"
```

Output creation is exclusive. Existing files are never overwritten. Both input and output paths must remain inside the project root.

## Integration boundary with Part 06

Part 06 currently provides a point-in-time portfolio analysis; a single snapshot is not a historical return series. Part 07 therefore does not infer historical risk from Part 06's snapshot or reconstruct missing NAV history. A flow-adjusted NAV or total-return index must be supplied explicitly. Multi-asset covariance, contribution-to-risk, portfolio aggregation, benchmark-relative risk, FX, stress testing, Monte Carlo simulation and external market-data retrieval are outside this MVP.

## Precision and limitations

The existing Parts 04–06 financial engines continue to use their own deterministic Decimal policies. Part 07 uses NumPy IEEE-754 float64 for statistical estimation and records this policy in each report. The original observation strings and input SHA-256 remain traceable; this risk module is not an accounting ledger and does not write to PostgreSQL.

At fewer than 250 return observations, the report warns that tail-risk estimates may be statistically unstable. No database, network, broker, market-data API, Docker, model, or LLM is used. Synthetic fixtures are only for automated tests and the demonstration sample.
