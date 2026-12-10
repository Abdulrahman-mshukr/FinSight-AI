# Part 07 — Methodology and Formula Register

| Measure | Definition | Implementation note |
|---|---|---|
| Simple return | `r_t = V_t / V_(t-1) - 1` | Applied to supplied NAV/index levels. |
| Historical VaR | `VaR_c = -Q_(1-c)(r)` | Empirical lower-tail quantile; linear interpolation. |
| Historical CVaR | `CVaR_c = -mean(r : r <= Q_(1-c))` | Tail sample is disclosed in the output. |
| Normal VaR | `-(mu + sigma * z_(1-c))` | Normality assumption; not conflated with historical VaR. |
| Normal CVaR | `-(mu - sigma * phi(z_(1-c))/(1-c))` | Continuous normal lower-tail expected shortfall. |
| Period volatility | `s(r), ddof=1` | Sample standard deviation. |
| Annualised volatility | `s(r) * sqrt(P)` | P = 252 daily, 52 weekly, 12 monthly. |
| Drawdown | `V_t / max(V_0..V_t) - 1` | Maximum is the minimum drawdown in the path. |
| MAE | `mean(abs(y - y_hat))` | One-step walk-forward forecast test. |
| RMSE | `sqrt(mean((y-y_hat)^2))` | One-step walk-forward forecast test. |
| Direction accuracy | `mean(sign(y) == sign(y_hat))` | Zero is grouped with non-negative returns. |

## Forecast candidate models

1. `ZERO_RETURN`: predicts 0 for each future period.
2. `HISTORICAL_MEAN`: predicts the mean of the training returns.
3. `LINEAR_AR`: linear least-squares autoregression with five lags and an intercept. Each fold is trained strictly on observations before its forecast target.

Model selection uses walk-forward MAE, with RMSE then method name as deterministic tie-breakers. The selected candidate is refitted using all supplied returns for the requested horizon. No random train/test split is used.

## VaR backtest

The 95% rolling historical VaR backtest estimates the lower 5% empirical quantile from the preceding `var_lookback` observations and tests the next observation. The output includes count, test sample size, exception rate and observed/expected ratio. It does not claim formal statistical coverage acceptance.

## Numeric policy

Input values are decimal strings and validated as finite positive Decimal values. Statistical calculations convert values to NumPy float64. This is an explicit statistical approximation boundary; Parts 04–06 monetary accounting/valuation calculations remain unchanged and retain their Decimal rules. Input SHA-256 is captured before analysis.

Forecast simple returns are floored at `-0.999999` so a projected NAV/index level remains positive; this is a mathematical guard, not an economic forecast assumption. `var_amount` and `cvar_amount` are expressed in the units of the latest supplied series level (currency units for NAV, index points for a total-return index). Forecast output does not assign future calendar dates because market holidays and the supplied sampling calendar are not inferred.
