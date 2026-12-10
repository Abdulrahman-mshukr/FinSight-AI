# FinSight AI — Part 06: Portfolio Analytics

**Status:** Implementation package for local installation and owner acceptance.

## Features

- Ledger-based cash reconstruction and instrument positions.
- FIFO lot accounting with acquisition/disposal fees treated consistently.
- Market valuation from explicit, dated, user-supplied prices.
- Realised and unrealised P/L, dividend and interest income, fees and external capital flows.
- Portfolio, asset-class and sector allocation; top-five positions; HHI and effective position count.
- Optional Modified Dietz period return using ledger DEPOSIT/WITHDRAWAL transactions.
- Deterministic Decimal calculations, input hashing, root-contained CLI paths and exclusive report writes.

## Run

From the FinSight AI root with the existing virtual environment:

```powershell
.\.venv\Scripts\python.exe -m finsight.portfolio --help
.\.venv\Scripts\python.exe -m finsight.portfolio analyze --root . --input config/portfolio/portfolio_sample.json --output temp/portfolio-sample-report.json
```

The sample is synthetic. The report output path must not already exist.

## Important scope boundaries

This release accepts only one portfolio currency and does not perform FX conversion. It does not import opening security lots; provide complete acquisition/disposal history for each open holding to preserve FIFO cost basis. It does not retrieve live prices, connect to brokers, import brokerage statements, or persist to PostgreSQL. Prices and transactions must be provided and reviewed by the operator. It does not implement short-selling, margin, corporate actions, taxes, TWR, IRR, Sharpe ratio, volatility or benchmark comparison. Those are future scoped capabilities, not implicit behaviours.

See `methodology.md` for full accounting and performance conventions.
