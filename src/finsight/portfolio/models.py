from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
import re
from typing import Any, Mapping


class PortfolioInputError(ValueError):
    """Raised when portfolio inputs are malformed or economically inconsistent."""


_SYMBOL = re.compile(r"^[A-Z0-9][A-Z0-9.\-]{0,19}$")
_TRANSACTION_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,79}$")
_ALLOWED_ASSET_CLASSES = {"EQUITY", "ETF", "FIXED_INCOME", "FUND", "COMMODITY", "OTHER"}
_ALLOWED_TRANSACTION_TYPES = {"BUY", "SELL", "DIVIDEND", "INTEREST", "FEE", "DEPOSIT", "WITHDRAWAL"}


def _mapping(value: Any, field_name: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise PortfolioInputError(f"{field_name} must be a JSON object")
    return value


def _text(value: Any, field_name: str, *, maximum: int = 300) -> str:
    if not isinstance(value, str) or not value.strip():
        raise PortfolioInputError(f"{field_name} is required and must be a non-empty string")
    result = value.strip()
    if len(result) > maximum:
        raise PortfolioInputError(f"{field_name} exceeds {maximum} characters")
    return result


def _optional_text(value: Any, field_name: str, *, maximum: int = 200) -> str | None:
    if value in (None, ""):
        return None
    return _text(value, field_name, maximum=maximum)


def _decimal(value: Any, field_name: str) -> Decimal:
    if isinstance(value, (bool, float)):
        raise PortfolioInputError(f"{field_name} must be a decimal string, integer, or Decimal; binary floats are not accepted")
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise PortfolioInputError(f"{field_name} must be a decimal value") from exc
    if not result.is_finite():
        raise PortfolioInputError(f"{field_name} must be finite")
    return result


def _positive(value: Any, field_name: str) -> Decimal:
    result = _decimal(value, field_name)
    if result <= 0:
        raise PortfolioInputError(f"{field_name} must be greater than zero")
    return result


def _non_negative(value: Any, field_name: str) -> Decimal:
    result = _decimal(value, field_name)
    if result < 0:
        raise PortfolioInputError(f"{field_name} must be non-negative")
    return result


def _date(value: Any, field_name: str) -> date:
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value))
    except (TypeError, ValueError) as exc:
        raise PortfolioInputError(f"{field_name} must be an ISO YYYY-MM-DD date") from exc


def _symbol(value: Any, field_name: str) -> str:
    result = _text(value, field_name, maximum=20).upper()
    if not _SYMBOL.fullmatch(result):
        raise PortfolioInputError(f"{field_name} must contain 1-20 uppercase letters, digits, dots or hyphens")
    return result


@dataclass(frozen=True, slots=True)
class Instrument:
    symbol: str
    name: str
    asset_class: str
    sector: str | None
    currency: str

    @classmethod
    def from_mapping(cls, value: Any, index: int, portfolio_currency: str) -> "Instrument":
        row = _mapping(value, f"instruments[{index}]")
        symbol = _symbol(row.get("symbol"), f"instruments[{index}].symbol")
        name = _text(row.get("name"), f"instruments[{index}].name", maximum=200)
        asset_class = _text(row.get("asset_class"), f"instruments[{index}].asset_class", maximum=30).upper()
        if asset_class not in _ALLOWED_ASSET_CLASSES:
            raise PortfolioInputError(f"instruments[{index}].asset_class must be one of {sorted(_ALLOWED_ASSET_CLASSES)}")
        sector = _optional_text(row.get("sector"), f"instruments[{index}].sector", maximum=120)
        currency = _text(row.get("currency", portfolio_currency), f"instruments[{index}].currency", maximum=3).upper()
        if not re.fullmatch(r"[A-Z]{3}", currency):
            raise PortfolioInputError(f"instruments[{index}].currency must be a three-letter uppercase code")
        if currency != portfolio_currency:
            raise PortfolioInputError("multi-currency portfolios and FX conversion are not supported in this release")
        return cls(symbol, name, asset_class, sector, currency)


@dataclass(frozen=True, slots=True)
class PortfolioTransaction:
    transaction_id: str
    transaction_date: date
    transaction_type: str
    symbol: str | None
    quantity: Decimal | None
    price: Decimal | None
    fees: Decimal
    amount: Decimal | None
    note: str

    @classmethod
    def from_mapping(cls, value: Any, index: int, instrument_symbols: set[str], as_of_date: date) -> "PortfolioTransaction":
        row = _mapping(value, f"transactions[{index}]")
        transaction_id = _text(row.get("transaction_id"), f"transactions[{index}].transaction_id", maximum=80)
        if not _TRANSACTION_ID.fullmatch(transaction_id):
            raise PortfolioInputError(f"transactions[{index}].transaction_id contains unsupported characters")
        transaction_date = _date(row.get("date"), f"transactions[{index}].date")
        if transaction_date > as_of_date:
            raise PortfolioInputError(f"transactions[{index}].date cannot be after as_of_date")
        transaction_type = _text(row.get("type"), f"transactions[{index}].type", maximum=20).upper()
        if transaction_type not in _ALLOWED_TRANSACTION_TYPES:
            raise PortfolioInputError(f"transactions[{index}].type must be one of {sorted(_ALLOWED_TRANSACTION_TYPES)}")
        symbol_raw = row.get("symbol")
        symbol = _symbol(symbol_raw, f"transactions[{index}].symbol") if symbol_raw not in (None, "") else None
        quantity = _positive(row.get("quantity"), f"transactions[{index}].quantity") if row.get("quantity") is not None else None
        price = _positive(row.get("price"), f"transactions[{index}].price") if row.get("price") is not None else None
        fees = _non_negative(row.get("fees", "0"), f"transactions[{index}].fees")
        amount = _positive(row.get("amount"), f"transactions[{index}].amount") if row.get("amount") is not None else None
        note_raw = row.get("note", "")
        if not isinstance(note_raw, str) or len(note_raw) > 500:
            raise PortfolioInputError(f"transactions[{index}].note must be a string no longer than 500 characters")

        if transaction_type in {"BUY", "SELL"}:
            if symbol is None or symbol not in instrument_symbols:
                raise PortfolioInputError(f"transactions[{index}] {transaction_type} requires a declared instrument symbol")
            if quantity is None or price is None:
                raise PortfolioInputError(f"transactions[{index}] {transaction_type} requires positive quantity and price")
            if amount is not None:
                raise PortfolioInputError(f"transactions[{index}] {transaction_type} must not include amount")
        else:
            if quantity is not None or price is not None or fees != 0:
                raise PortfolioInputError(f"transactions[{index}] {transaction_type} must not include quantity, price or fees; use amount")
            if amount is None:
                raise PortfolioInputError(f"transactions[{index}] {transaction_type} requires a positive amount")
            if transaction_type in {"DIVIDEND", "INTEREST"} and symbol is not None and symbol not in instrument_symbols:
                raise PortfolioInputError(f"transactions[{index}] references an undeclared instrument")
            if transaction_type not in {"DIVIDEND", "INTEREST"} and symbol is not None:
                raise PortfolioInputError(f"transactions[{index}] {transaction_type} must not specify symbol")
        return cls(transaction_id, transaction_date, transaction_type, symbol, quantity, price, fees, amount, note_raw.strip())


@dataclass(frozen=True, slots=True)
class MarketPrice:
    symbol: str
    price_date: date
    price: Decimal


@dataclass(frozen=True, slots=True)
class PerformancePeriod:
    start_date: date
    beginning_market_value: Decimal


@dataclass(frozen=True, slots=True)
class PortfolioRequest:
    schema_version: int
    portfolio_id: str
    portfolio_name: str
    as_of_date: date
    currency: str
    opening_cash: Decimal
    instruments: tuple[Instrument, ...]
    transactions: tuple[PortfolioTransaction, ...]
    market_prices: tuple[MarketPrice, ...]
    performance: PerformancePeriod | None
    prepared_by: str
    assumption_notes: str
    is_synthetic: bool

    @classmethod
    def from_mapping(cls, value: Any) -> "PortfolioRequest":
        row = _mapping(value, "input")
        if row.get("schema_version") != 1:
            raise PortfolioInputError("schema_version must equal 1")
        portfolio = _mapping(row.get("portfolio"), "portfolio")
        portfolio_id = _text(portfolio.get("portfolio_id"), "portfolio.portfolio_id", maximum=100)
        portfolio_name = _text(portfolio.get("portfolio_name"), "portfolio.portfolio_name", maximum=200)
        as_of_date = _date(row.get("as_of_date"), "as_of_date")
        currency = _text(row.get("currency"), "currency", maximum=3).upper()
        if not re.fullmatch(r"[A-Z]{3}", currency):
            raise PortfolioInputError("currency must be a three-letter uppercase code")
        opening_cash = _non_negative(row.get("opening_cash", "0"), "opening_cash")

        raw_instruments = row.get("instruments")
        if not isinstance(raw_instruments, list) or not raw_instruments:
            raise PortfolioInputError("instruments must be a non-empty array")
        instruments = tuple(Instrument.from_mapping(item, index, currency) for index, item in enumerate(raw_instruments))
        symbols = [item.symbol for item in instruments]
        if len(symbols) != len(set(symbols)):
            raise PortfolioInputError("instrument symbols must be unique")
        symbol_set = set(symbols)

        raw_transactions = row.get("transactions", [])
        if not isinstance(raw_transactions, list) or len(raw_transactions) > 100000:
            raise PortfolioInputError("transactions must be an array containing no more than 100000 rows")
        transactions = tuple(
            PortfolioTransaction.from_mapping(item, index, symbol_set, as_of_date)
            for index, item in enumerate(raw_transactions)
        )
        ids = [item.transaction_id for item in transactions]
        if len(ids) != len(set(ids)):
            raise PortfolioInputError("transaction_id values must be unique")
        if any(right.transaction_date < left.transaction_date for left, right in zip(transactions, transactions[1:])):
            raise PortfolioInputError("transactions must be supplied in chronological order; same-day order is preserved")

        raw_prices = row.get("market_prices")
        if not isinstance(raw_prices, list):
            raise PortfolioInputError("market_prices must be an array")
        market_prices: list[MarketPrice] = []
        for index, raw in enumerate(raw_prices):
            price_row = _mapping(raw, f"market_prices[{index}]")
            symbol = _symbol(price_row.get("symbol"), f"market_prices[{index}].symbol")
            if symbol not in symbol_set:
                raise PortfolioInputError(f"market_prices[{index}] references undeclared instrument {symbol}")
            price_date = _date(price_row.get("date"), f"market_prices[{index}].date")
            if price_date > as_of_date:
                raise PortfolioInputError(f"market_prices[{index}].date cannot be after as_of_date")
            market_prices.append(MarketPrice(symbol, price_date, _positive(price_row.get("price"), f"market_prices[{index}].price")))
        price_symbols = [item.symbol for item in market_prices]
        if len(price_symbols) != len(set(price_symbols)):
            raise PortfolioInputError("market_prices must contain at most one price per symbol")

        performance = None
        raw_performance = row.get("performance")
        if raw_performance is not None:
            period_row = _mapping(raw_performance, "performance")
            start_date = _date(period_row.get("start_date"), "performance.start_date")
            if start_date >= as_of_date:
                raise PortfolioInputError("performance.start_date must be before as_of_date")
            performance = PerformancePeriod(
                start_date=start_date,
                beginning_market_value=_non_negative(period_row.get("beginning_market_value"), "performance.beginning_market_value"),
            )

        provenance = _mapping(row.get("provenance", {}), "provenance")
        prepared_by = _text(provenance.get("prepared_by", "FinSight AI"), "provenance.prepared_by", maximum=200)
        assumption_notes_raw = provenance.get("assumption_notes", "")
        if not isinstance(assumption_notes_raw, str) or len(assumption_notes_raw) > 4000:
            raise PortfolioInputError("provenance.assumption_notes must be a string no longer than 4000 characters")
        is_synthetic = provenance.get("is_synthetic", False)
        if not isinstance(is_synthetic, bool):
            raise PortfolioInputError("provenance.is_synthetic must be a boolean")

        return cls(
            schema_version=1, portfolio_id=portfolio_id, portfolio_name=portfolio_name,
            as_of_date=as_of_date, currency=currency, opening_cash=opening_cash,
            instruments=instruments, transactions=transactions, market_prices=tuple(market_prices),
            performance=performance, prepared_by=prepared_by,
            assumption_notes=assumption_notes_raw.strip(), is_synthetic=is_synthetic,
        )
