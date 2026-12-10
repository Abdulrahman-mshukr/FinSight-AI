# Part 06 — Portfolio Analytics Methodology

## Purpose

This release analyses a user-supplied portfolio ledger and user-supplied as-of prices. It is deliberately deterministic and local. It does not connect to brokers, exchanges, market-data services, PostgreSQL or Docker.

## Accounting conventions

- One reporting currency per portfolio. Foreign-exchange conversion is not performed.
- Cash is reconstructed from opening cash and the chronological transaction ledger.
- For reliable FIFO cost basis, supply the acquisition and disposal history for every open position; opening security lots are not imported in this release.
- BUY fees are capitalised into FIFO lot cost basis.
- SELL fees reduce net sale proceeds before realised profit or loss is calculated.
- SELL orders consume the oldest open lots first (FIFO). Selling more than the available quantity is rejected; short positions and margin are not supported.
- DIVIDEND and INTEREST are income cash receipts.
- FEE is an external portfolio cash expense and is shown separately.
- DEPOSIT and WITHDRAWAL are external capital flows and are excluded from Modified Dietz investment return numerator as capital movements.
- No corporate actions, tax lots, accrued interest, options, derivatives, leverage or tax treatment are modelled.

## Valuation

For each open instrument, market value equals remaining quantity multiplied by the supplied positive market price. Every open position must have one price dated on or before the as-of date. Prices more than seven calendar days old are flagged; they are never refreshed automatically.

Portfolio value equals instrument market values plus reconstructed cash. Instrument, asset-class and sector weights use total portfolio value as the denominator. Cash appears as its own allocation bucket. Sector is `UNCLASSIFIED` when not provided.

## Realised and unrealised profit/loss

FIFO cost basis is maintained per acquisition lot. Acquisition fees increase the lot's unit cost. On disposal, net proceeds after disposal fees are matched against the FIFO cost released. Remaining open lot cost basis is compared with supplied market value to calculate unrealised P/L.

Standalone FEE transactions are shown separately. The `net_attributed_pnl_excluding_external_flows` field combines realised P/L, unrealised P/L and cash income, then subtracts standalone fees. Trade fees are already reflected in realised/unrealised P/L and are not subtracted a second time.

## Concentration

The Herfindahl–Hirschman Index (HHI) is the sum of squared portfolio weights for each open instrument plus cash. The effective number of positions is the reciprocal of HHI. These are descriptive concentration statistics, not regulatory classifications. A report warning is emitted at HHI >= 0.25 as an internal review heuristic only; it is not a regulatory or investment-risk threshold.

## Performance — Modified Dietz

Performance is computed only when the input supplies `performance.start_date` and `performance.beginning_market_value`. Ending value is the calculated portfolio value at `as_of_date`. DEPOSIT and WITHDRAWAL transactions between the start and end dates are used as signed external flows.

For a period of `D` calendar days, a flow on date `t` receives weight `(end_date - t) / D`. A start-date flow has weight 1; an end-date flow has weight 0. The return is `(ending value - beginning value - sum(external flows)) / (beginning value + sum(weighted external flows))`. A zero or negative denominator results in `not_computable`, not a fabricated return.

The Modified Dietz return is an approximation for periods with external flows. It is not time-weighted return (TWR), money-weighted IRR, Sharpe ratio, volatility, benchmark-relative performance or a risk forecast.

## Numeric and output policy

- Python `Decimal`, 50 significant digits and `ROUND_HALF_EVEN` are used for calculations.
- Binary floating-point inputs are rejected.
- No display rounding is applied in the machine-readable report.
- JSON output uses exclusive creation; an existing report is never overwritten.
- Input SHA256 is included as provenance.
