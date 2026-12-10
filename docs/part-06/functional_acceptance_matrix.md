# Part 06 Functional Acceptance Matrix

| ID | Requirement | Acceptance evidence |
|---|---|---|
| P06-01 | Strict portfolio and instrument validation | model tests |
| P06-02 | Reject binary floats, non-finite and invalid decimal values | model tests |
| P06-03 | One currency per portfolio; no implicit FX | model tests |
| P06-04 | Chronological transaction ledger and unique IDs | model tests |
| P06-05 | Cash reconstruction from opening cash and ledger | engine tests |
| P06-06 | BUY fees capitalised into FIFO lot cost | engine tests |
| P06-07 | SELL fees deducted from proceeds and realised P/L | engine tests |
| P06-08 | FIFO disposals and reject overselling | engine tests |
| P06-09 | Dividends, interest, standalone fees and external flows | engine tests |
| P06-10 | Require supplied prices for open positions; flag stale prices | engine tests |
| P06-11 | Market value, P/L, allocation and concentration | engine tests |
| P06-12 | Optional Modified Dietz period return | performance tests |
| P06-13 | Deterministic ROUND_HALF_EVEN and 50-digit Decimal | engine tests |
| P06-14 | Input SHA256, path containment and exclusive outputs | IO/CLI tests |
| P06-15 | English and formal Arabic documentation | package review |
| P06-16 | Combined Part 03–06 suite and live CLI checks | implementation evidence |

## Explicitly gated or out of scope

No market-data retrieval, broker connectivity, FX conversion, database connection, persistence, migrations, TWR, IRR, benchmark comparison, tax, leverage, short selling, options, derivatives or forecasts.
