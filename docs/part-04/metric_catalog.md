# Part 04 — Financial Metric Catalogue and Formula Notes

All ratios are returned as decimal ratios (for example, `0.25` means 25%). The engine does not apply display rounding. Amounts are expressed in the same base currency/unit grouping as the input after explicit scale application. Each result records its formula, inputs, source references, status and reason when unavailable.

| Metric | Formula / rule | Conditions |
|---|---|---|
| Gross profit | Reported gross profit; otherwise revenue − cost of revenue | Derived only when cost is a non-negative magnitude |
| Gross margin | Gross profit / revenue | Same period, currency and unit |
| Operating margin | Operating income / revenue | Same period, currency and unit |
| Net margin | Net income / revenue | Same period, currency and unit |
| ROA | Net income / average assets | Requires exact opening and closing balance sheets |
| ROE | Net income / average equity | Requires exact opening and closing balance sheets |
| Current ratio | Current assets / current liabilities | Same instant balance sheet |
| Quick ratio | (Current assets − inventory) / current liabilities | Inventory must be present; prepaid expenses are not separately mapped in the current starter concept set |
| Cash ratio | Cash and equivalents / current liabilities | Same instant balance sheet |
| Working capital | Current assets − current liabilities | Same instant balance sheet |
| Debt ratio | Liabilities / assets | Same instant balance sheet |
| Debt-to-equity | Liabilities / stockholders' equity | Same instant balance sheet |
| Equity ratio | Stockholders' equity / assets | Same instant balance sheet |
| Asset turnover | Revenue / average assets | Requires exact opening and closing balance sheets |
| Inventory turnover | Cost of revenue / average inventory | Requires opening and closing inventory |
| Days inventory outstanding | Days in period / inventory turnover | Derived only when turnover is computable |
| Receivables turnover | Revenue / average receivables | Requires opening and closing receivables |
| Days sales outstanding | Days in period / receivables turnover | Derived only when turnover is computable |
| Free cash flow | Operating cash flow − abs(capital expenditure) | Capex concept is treated as cash-spend magnitude; see limitation below |
| Net cash flow from three activities | CFO + CFI + CFF | Excludes FX translation and other reconciliation lines |
| Operating cash flow to net income | CFO / net income | Same duration and currency/unit |
| YoY growth | (current − prior same fiscal period) / abs(prior same fiscal period) | Prior base must be positive; annual FY-to-FY or Q1–Q4 same-quarter YoY only |

## Explicit exclusions

- Interest coverage is omitted because the starter Part 03 canonical concept map does not currently include a dedicated interest-expense fact.
- Days payable outstanding is omitted because the current starter mapping does not include trade payables.
- ROIC, EBITDA margin, cash conversion cycle and advanced earnings-quality metrics are deferred until the necessary concepts and definitions are agreed.
- No universal “good/bad” threshold is encoded. Interpretation depends on industry, period, accounting policy and company context.
- No currency conversion occurs. Facts in USD and SAR produce separate reports.

## Sign and period caveats

- `capital_expenditure` is the XBRL payments-to-acquire-property-plant-and-equipment concept. The engine subtracts its absolute magnitude for a stable cash-spend convention. Review source sign/context for any non-standard issuer mapping before relying on the derived FCF.
- Negative or zero prior-year bases do not produce percentage growth; the metric is marked `not_computable` to avoid misleading turn-around percentages.
- Duration period lengths are included in the period model. Annual and quarterly YoY comparisons must match the same fiscal label and year-minus-one; adjacent-quarter and cumulative YTD values are not substituted.
- Average balance metrics require the exact prior-day balance-sheet fact. The engine does not interpolate or average from an arbitrary prior period.

## Decimal precision and rounding policy

Financial calculations use explicit Decimal contexts and do not inherit the caller's rounding mode. Base/source-value conversion uses 50 significant digits with `ROUND_HALF_EVEN`; ratio division uses 34 significant digits with `ROUND_HALF_EVEN`. No additional presentation or display rounding is applied. Accordingly, the phrase *unrounded result* means no display rounding; it does not mean that finite-precision Decimal division has infinite precision. These settings make calculated results deterministic.
