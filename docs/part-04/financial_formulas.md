# Part 04 — Financial Formula Reference

All calculated ratios are returned as decimal ratios calculated at 34 significant digits using ROUND_HALF_EVEN, without additional display rounding. For example, `0.25` represents 25%. Amounts are in the group's base unit after one application of the explicit Part 03 scale. Every metric records its formula, required inputs, source references, status and any reason it could not be computed.

| Metric | Formula | Safeguard |
|---|---|---|
| Gross profit | reported gross profit; otherwise revenue − cost of revenue | Derivation only when cost is a non-negative magnitude |
| Gross margin | gross profit / revenue | Same period and monetary group |
| Operating margin | operating income / revenue | Same period and monetary group |
| Net margin | net income / revenue | Same period and monetary group |
| Return on assets | net income / average assets | Exact opening and closing balance sheets |
| Return on equity | net income / average equity | Exact opening and closing balance sheets |
| Current ratio | current assets / current liabilities | Same as-of balance sheet |
| Quick ratio | (current assets − inventory) / current liabilities | Inventory must be present |
| Cash ratio | cash and equivalents / current liabilities | Same as-of balance sheet |
| Working capital | current assets − current liabilities | Same as-of balance sheet |
| Debt ratio | liabilities / assets | Same as-of balance sheet |
| Debt-to-equity | liabilities / stockholders' equity | Same as-of balance sheet |
| Equity ratio | stockholders' equity / assets | Same as-of balance sheet |
| Asset turnover | revenue / average assets | Exact opening and closing balance sheets |
| Inventory turnover | cost of revenue / average inventory | Exact opening and closing inventory; non-negative expense convention |
| Days inventory outstanding | days in period / inventory turnover | Only when turnover is computable |
| Receivables turnover | revenue / average receivables | Exact opening and closing receivables |
| Days sales outstanding | days in period / receivables turnover | Only when turnover is computable |
| Free cash flow | operating cash flow − abs(capital expenditure) | Capex is treated as cash-spend magnitude |
| Net cash flow from three activities | CFO + CFI + CFF | Excludes FX translation and other reconciliation lines |
| Operating cash flow to net income | CFO / net income | Same duration and monetary group |
| YoY growth | (current − prior-year same fiscal period) / abs(prior-year same fiscal period) | Prior-period base must be positive |

## Excluded pending data definitions

Interest coverage, days payable outstanding, ROIC, EBITDA margin, cash conversion cycle and advanced earnings-quality metrics are not included because the current Part 03 starter concept map does not guarantee the required consistent source concepts. No universal good/bad thresholds are encoded. No currency conversion occurs.

## Decimal precision and rounding policy

Financial calculations use explicit Decimal contexts and do not inherit the caller's rounding mode. Base/source-value conversion uses 50 significant digits with `ROUND_HALF_EVEN`; ratio division uses 34 significant digits with `ROUND_HALF_EVEN`. No additional presentation or display rounding is applied. Accordingly, the phrase *unrounded result* means no display rounding; it does not mean that finite-precision Decimal division has infinite precision. These settings make calculated results deterministic.
