from __future__ import annotations

from collections import defaultdict
from datetime import date
from decimal import Decimal, ROUND_HALF_EVEN, localcontext
from typing import Any

from .models import PortfolioInputError, PortfolioRequest, PortfolioTransaction

MODEL_VERSION = "portfolio-1.0.0"
DECIMAL_PRECISION = 50
STALE_PRICE_WARNING_DAYS = 7
_ZERO = Decimal("0")
_ONE = Decimal("1")
_HUNDRED = Decimal("100")


def _text(value: Decimal) -> str:
    return format(value, "f")


def _ratio(numerator: Decimal, denominator: Decimal) -> Decimal | None:
    if denominator == 0:
        return None
    return numerator / denominator


def _external_cash_flows(transactions: tuple[PortfolioTransaction, ...], start_date: date, end_date: date) -> list[tuple[date, Decimal, str]]:
    flows = []
    for transaction in transactions:
        if start_date <= transaction.transaction_date <= end_date and transaction.transaction_type in {"DEPOSIT", "WITHDRAWAL"}:
            amount = transaction.amount if transaction.amount is not None else _ZERO
            signed = amount if transaction.transaction_type == "DEPOSIT" else -amount
            flows.append((transaction.transaction_date, signed, transaction.transaction_id))
    return flows


class PortfolioAnalyticsEngine:
    """Deterministic portfolio book, allocation and Modified Dietz analytics."""

    def analyze(self, request: PortfolioRequest, *, input_sha256: str | None = None) -> dict[str, Any]:
        if not isinstance(request, PortfolioRequest):
            raise PortfolioInputError("request must be a validated PortfolioRequest")

        with localcontext() as ctx:
            ctx.prec = DECIMAL_PRECISION
            ctx.rounding = ROUND_HALF_EVEN
            instruments = {item.symbol: item for item in request.instruments}
            prices = {item.symbol: item for item in request.market_prices}
            lots: dict[str, list[dict[str, Decimal | date]]] = defaultdict(list)
            cash = request.opening_cash
            realized_pnl = _ZERO
            dividends = _ZERO
            interest = _ZERO
            standalone_fees = _ZERO
            buy_fees = _ZERO
            sell_fees = _ZERO
            gross_buys = _ZERO
            gross_sells = _ZERO
            transaction_counts: dict[str, int] = defaultdict(int)

            for transaction in request.transactions:
                kind = transaction.transaction_type
                transaction_counts[kind] += 1
                if kind == "BUY":
                    assert transaction.quantity is not None and transaction.price is not None and transaction.symbol is not None
                    gross = transaction.quantity * transaction.price
                    total_cost = gross + transaction.fees
                    cash -= total_cost
                    if cash < 0:
                        raise PortfolioInputError(f"insufficient cash for BUY transaction {transaction.transaction_id}; margin and borrowing are not supported")
                    unit_cost = total_cost / transaction.quantity
                    lots[transaction.symbol].append({"date": transaction.transaction_date, "quantity": transaction.quantity, "unit_cost": unit_cost})
                    gross_buys += gross
                    buy_fees += transaction.fees
                elif kind == "SELL":
                    assert transaction.quantity is not None and transaction.price is not None and transaction.symbol is not None
                    remaining = transaction.quantity
                    available = sum((lot["quantity"] for lot in lots[transaction.symbol]), _ZERO)
                    if remaining > available:
                        raise PortfolioInputError(f"SELL transaction {transaction.transaction_id} exceeds available FIFO quantity; short selling is not supported")
                    gross = transaction.quantity * transaction.price
                    net_proceeds = gross - transaction.fees
                    if net_proceeds < 0:
                        raise PortfolioInputError(f"SELL transaction {transaction.transaction_id} fees exceed gross proceeds")
                    cost_released = _ZERO
                    while remaining > 0:
                        lot = lots[transaction.symbol][0]
                        lot_quantity = lot["quantity"]
                        take = min(remaining, lot_quantity)
                        cost_released += take * lot["unit_cost"]
                        left = lot_quantity - take
                        remaining -= take
                        if left == 0:
                            lots[transaction.symbol].pop(0)
                        else:
                            lot["quantity"] = left
                    realized_pnl += net_proceeds - cost_released
                    cash += net_proceeds
                    gross_sells += gross
                    sell_fees += transaction.fees
                elif kind == "DIVIDEND":
                    assert transaction.amount is not None
                    cash += transaction.amount
                    dividends += transaction.amount
                elif kind == "INTEREST":
                    assert transaction.amount is not None
                    cash += transaction.amount
                    interest += transaction.amount
                elif kind == "FEE":
                    assert transaction.amount is not None
                    cash -= transaction.amount
                    if cash < 0:
                        raise PortfolioInputError(f"insufficient cash for FEE transaction {transaction.transaction_id}")
                    standalone_fees += transaction.amount
                elif kind == "DEPOSIT":
                    assert transaction.amount is not None
                    cash += transaction.amount
                elif kind == "WITHDRAWAL":
                    assert transaction.amount is not None
                    cash -= transaction.amount
                    if cash < 0:
                        raise PortfolioInputError(f"insufficient cash for WITHDRAWAL transaction {transaction.transaction_id}")

            position_rows: list[dict[str, Any]] = []
            total_market_value = _ZERO
            total_cost_basis = _ZERO
            unrealized_pnl = _ZERO
            allocation_values: dict[str, Decimal] = defaultdict(Decimal)
            sector_values: dict[str, Decimal] = defaultdict(Decimal)
            stale_price_warnings: list[str] = []

            for symbol in sorted(lots):
                remaining_lots = lots[symbol]
                quantity = sum((lot["quantity"] for lot in remaining_lots), _ZERO)
                if quantity <= 0:
                    continue
                if symbol not in prices:
                    raise PortfolioInputError(f"missing market price for open position {symbol}; automatic price retrieval is not supported")
                quote = prices[symbol]
                instrument = instruments[symbol]
                cost_basis = sum((lot["quantity"] * lot["unit_cost"] for lot in remaining_lots), _ZERO)
                market_value = quantity * quote.price
                position_unrealized = market_value - cost_basis
                total_market_value += market_value
                total_cost_basis += cost_basis
                unrealized_pnl += position_unrealized
                allocation_values[instrument.asset_class] += market_value
                sector_values[instrument.sector or "UNCLASSIFIED"] += market_value
                age_days = (request.as_of_date - quote.price_date).days
                if age_days > STALE_PRICE_WARNING_DAYS:
                    stale_price_warnings.append(f"{symbol} price is {age_days} days old; review price freshness.")
                position_rows.append({
                    "symbol": symbol,
                    "name": instrument.name,
                    "asset_class": instrument.asset_class,
                    "sector": instrument.sector,
                    "quantity": _text(quantity),
                    "average_cost_per_unit": _text(cost_basis / quantity),
                    "total_cost_basis": _text(cost_basis),
                    "market_price": _text(quote.price),
                    "market_price_date": quote.price_date.isoformat(),
                    "market_value": _text(market_value),
                    "unrealized_pnl": _text(position_unrealized),
                    "price_age_days": age_days,
                })

            total_value = cash + total_market_value
            allocation_values["CASH"] += cash
            sector_values["CASH_BALANCE"] += cash
            weights: list[Decimal] = []
            for row in position_rows:
                position_value = Decimal(row["market_value"])
                weight = _ratio(position_value, total_value)
                row["portfolio_weight"] = _text(weight) if weight is not None else None
                row["portfolio_weight_percent"] = _text(weight * _HUNDRED) if weight is not None else None
                if weight is not None:
                    weights.append(weight)

            cash_weight = _ratio(cash, total_value)
            if cash_weight is not None:
                weights.append(cash_weight)
            hhi = sum((weight * weight for weight in weights), _ZERO) if weights else None
            effective_holdings = _ratio(_ONE, hhi) if hhi is not None else None

            asset_allocation = self._allocation_rows(allocation_values, total_value)
            sector_allocation = self._allocation_rows(sector_values, total_value)
            top_positions = sorted(position_rows, key=lambda item: (-Decimal(item["market_value"]), item["symbol"]))[:5]

            performance = self._modified_dietz(request, total_value)
            fees_total = buy_fees + sell_fees + standalone_fees
            net_attributed_pnl = realized_pnl + unrealized_pnl + dividends + interest - standalone_fees
            warnings = stale_price_warnings[:]
            if hhi is not None and hhi >= Decimal("0.25"):
                warnings.append("Portfolio position concentration HHI is at least 0.25; review issuer and cash concentration.")
            if cash == 0:
                warnings.append("Portfolio has no cash balance at the as-of date.")
            if request.is_synthetic:
                warnings.append("This report uses synthetic or illustrative input data and is not a live portfolio valuation.")

            return {
                "schema_version": 1,
                "model_version": MODEL_VERSION,
                "status": "completed",
                "portfolio": {
                    "portfolio_id": request.portfolio_id,
                    "portfolio_name": request.portfolio_name,
                    "as_of_date": request.as_of_date.isoformat(),
                    "currency": request.currency,
                    "is_synthetic": request.is_synthetic,
                },
                "summary": {
                    "cash_balance": _text(cash),
                    "invested_market_value": _text(total_market_value),
                    "total_portfolio_value": _text(total_value),
                    "total_open_position_cost_basis": _text(total_cost_basis),
                    "realized_pnl_fifo_after_sell_fees": _text(realized_pnl),
                    "unrealized_pnl": _text(unrealized_pnl),
                    "dividend_income": _text(dividends),
                    "interest_income": _text(interest),
                    "standalone_fees": _text(standalone_fees),
                    "buy_fees_capitalised_in_cost_basis": _text(buy_fees),
                    "sell_fees_deducted_from_proceeds": _text(sell_fees),
                    "total_transaction_fees": _text(fees_total),
                    "net_attributed_pnl_excluding_external_flows": _text(net_attributed_pnl),
                    "position_count": len(position_rows),
                    "transaction_count": len(request.transactions),
                },
                "positions": position_rows,
                "allocation": {
                    "by_asset_class": asset_allocation,
                    "by_sector": sector_allocation,
                    "cash_weight": _text(cash_weight) if cash_weight is not None else None,
                },
                "concentration": {
                    "method": "HERFINDAHL_HIRSCHMAN_INDEX",
                    "hhi": _text(hhi) if hhi is not None else None,
                    "effective_number_of_positions": _text(effective_holdings) if effective_holdings is not None else None,
                    "top_five_positions": top_positions,
                    "includes_cash_as_a_separate_weight": True,
                },
                "performance": performance,
                "transaction_activity": {
                    "counts_by_type": dict(sorted(transaction_counts.items())),
                    "gross_buy_value": _text(gross_buys),
                    "gross_sell_value": _text(gross_sells),
                    "external_contributions": _text(sum((tx.amount for tx in request.transactions if tx.transaction_type == "DEPOSIT"), _ZERO)),
                    "external_withdrawals": _text(sum((tx.amount for tx in request.transactions if tx.transaction_type == "WITHDRAWAL"), _ZERO)),
                },
                "warnings": warnings,
                "provenance": {
                    "prepared_by": request.prepared_by,
                    "assumption_notes": request.assumption_notes,
                    "input_sha256": input_sha256,
                    "price_source": "user_supplied_input",
                    "automatic_price_retrieval": False,
                },
                "calculation_policy": {
                    "decimal_precision_significant_digits": DECIMAL_PRECISION,
                    "rounding_mode": "ROUND_HALF_EVEN",
                    "lot_accounting": "FIFO",
                    "performance_method": "MODIFIED_DIETZ",
                    "multi_currency_and_fx": "NOT_SUPPORTED",
                    "short_selling_and_margin": "NOT_SUPPORTED",
                    "database": "NOT_CONNECTED",
                    "network": "NOT_USED",
                },
                "disclaimer": "This report is a mechanical calculation from supplied transactions and prices. It is not investment advice, a recommendation, or a guarantee of performance.",
            }

    @staticmethod
    def _allocation_rows(values: dict[str, Decimal], total_value: Decimal) -> list[dict[str, str | None]]:
        rows = []
        for label, value in sorted(values.items(), key=lambda item: (-item[1], item[0])):
            weight = _ratio(value, total_value)
            rows.append({
                "classification": label,
                "market_value": _text(value),
                "weight": _text(weight) if weight is not None else None,
                "weight_percent": _text(weight * _HUNDRED) if weight is not None else None,
            })
        return rows

    def _modified_dietz(self, request: PortfolioRequest, ending_value: Decimal) -> dict[str, Any]:
        period = request.performance
        if period is None:
            return {"status": "not_computable", "reason": "performance.start_date and beginning_market_value were not supplied."}
        days = (request.as_of_date - period.start_date).days
        flows = _external_cash_flows(request.transactions, period.start_date, request.as_of_date)
        total_flows = _ZERO
        weighted_flows = _ZERO
        flow_rows = []
        for flow_date, amount, transaction_id in flows:
            weight = Decimal((request.as_of_date - flow_date).days) / Decimal(days)
            total_flows += amount
            weighted_flows += amount * weight
            flow_rows.append({
                "transaction_id": transaction_id,
                "date": flow_date.isoformat(),
                "signed_amount": _text(amount),
                "remaining_period_weight": _text(weight),
            })
        denominator = period.beginning_market_value + weighted_flows
        numerator = ending_value - period.beginning_market_value - total_flows
        result = _ratio(numerator, denominator)
        if result is None or denominator <= 0:
            return {
                "status": "not_computable",
                "reason": "Modified Dietz denominator is zero or negative; return is not reported.",
                "start_date": period.start_date.isoformat(),
                "end_date": request.as_of_date.isoformat(),
                "beginning_market_value": _text(period.beginning_market_value),
                "ending_market_value": _text(ending_value),
                "net_external_flows": _text(total_flows),
                "weighted_capital_base": _text(denominator),
                "external_flows": flow_rows,
            }
        return {
            "status": "computed",
            "method": "MODIFIED_DIETZ",
            "start_date": period.start_date.isoformat(),
            "end_date": request.as_of_date.isoformat(),
            "period_days": days,
            "beginning_market_value": _text(period.beginning_market_value),
            "ending_market_value": _text(ending_value),
            "net_external_flows": _text(total_flows),
            "profit_after_external_flows": _text(numerator),
            "weighted_capital_base": _text(denominator),
            "period_return": _text(result),
            "period_return_percent": _text(result * _HUNDRED),
            "external_flows": flow_rows,
            "flow_timing_convention": "FLOW_ON_START_DATE_WEIGHT_1; FLOW_ON_END_DATE_WEIGHT_0",
        }
