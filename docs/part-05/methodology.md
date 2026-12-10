# Part 05 DCF calculation policy

## Supported method

- Cash-flow basis: unlevered free cash flow to the firm (FCFF), explicitly supplied by the input author.
- Discount rate: WACC, explicitly supplied per scenario as a decimal fraction.
- Terminal value: Gordon-growth perpetuity.
- Discounting convention: annual year-end.
- Equity bridge: cash and equivalents less total debt, preferred equity, non-controlling interest and other claims.
- Share basis: diluted shares, with scale alignment checked against the monetary scale.

## Controls

1. WACC > 0 and WACC > terminal growth; terminal growth > −1.
2. Annual fiscal forecast years are consecutive and begin after the valuation year.
3. FCFF is never inferred from Part 04's operating-cash-flow-less-capex metric.
4. Negative FCFF and negative resulting equity value are retained and explicitly warned about.
5. The 3 × 3 sensitivity grid marks mathematically invalid rate combinations as `not_computable`.
6. Every decimal calculation uses a 50-significant-digit local Decimal context with `ROUND_HALF_EVEN`.
7. User input and generated output must remain within the project root; generated JSON uses exclusive creation.
8. Source notes and input SHA256 are retained in the report.

## Reconciliation boundary

The model does not estimate FCFF from EBIT, taxes, depreciation and amortisation, capital expenditure, or changes in working capital. Those components are not guaranteed to be complete in the currently approved canonical data mapping. An FCFF build-up module would need a separately specified data mapping, sign convention, missing-data policy, tax treatment, and reconciliation tests before it could safely replace explicit FCFF inputs.
