"""Kiran Reddy Lakku: holdings, valuation and reporting.

User stories US10-US12, US22-US24, US34-US36 and US46-US48.
All functions work on plain values or a single ``Position``.
"""
from .models import (
    TRANSACTION_KINDS, TradingError, is_int, require_non_negative, require_positive,
)


def validate_position(position):
    """US10: check that a holding, its reservation and its cost agree."""
    require_non_negative(position.quantity, "INVALID_QUANTITY")
    if not is_int(position.reserved) or not 0 <= position.reserved <= position.quantity:
        raise TradingError("INVALID_RESERVATION")
    require_non_negative(position.cost_basis, "INVALID_COST_BASIS")
    if position.quantity == 0 and position.cost_basis != 0:
        raise TradingError("INVALID_COST_BASIS")
    return position


def reserve_shares(position, quantity):
    """US11: hold free shares for a sell order; return how many stay free."""
    validate_position(position)
    require_positive(quantity, "INVALID_QUANTITY")
    if quantity > position.available:
        raise TradingError("INSUFFICIENT_SHARES")
    position.reserved += quantity
    return position.available


def release_shares(position, quantity):
    """US12: free held shares; return how many are now free."""
    validate_position(position)
    require_positive(quantity, "INVALID_QUANTITY")
    if quantity > position.reserved:
        raise TradingError("RELEASE_EXCEEDS_RESERVED")
    position.reserved -= quantity
    return position.available


def apply_buy_fill(position, quantity, price, fee):
    """US22: add bought shares and capitalise the fee into the cost basis."""
    validate_position(position)
    require_positive(quantity, "INVALID_QUANTITY")
    require_positive(price, "INVALID_PRICE")
    require_non_negative(fee, "INVALID_FEE")
    position.quantity += quantity
    position.cost_basis += quantity * price + fee
    return position


def apply_sell_fill(position, quantity, price, fee):
    """US23: remove sold shares at proportional cost; return the realised result."""
    validate_position(position)
    require_positive(quantity, "INVALID_QUANTITY")
    require_positive(price, "INVALID_PRICE")
    if quantity > position.available:
        raise TradingError("INSUFFICIENT_SHARES")
    released = position.cost_basis * quantity // position.quantity
    realized = calculate_realized_pnl(quantity, price, fee, released)
    position.quantity -= quantity
    position.cost_basis -= released
    position.realized_pnl += realized
    return realized


def calculate_realized_pnl(quantity, price, fee, cost_released):
    """US24: sale value less the fee and the cost of the shares sold."""
    require_positive(quantity, "INVALID_QUANTITY")
    require_positive(price, "INVALID_PRICE")
    require_non_negative(fee, "INVALID_FEE")
    require_non_negative(cost_released, "INVALID_COST_BASIS")
    return quantity * price - fee - cost_released


def calculate_market_value(quantity, price):
    """US34: value of a holding at the current price."""
    require_non_negative(quantity, "INVALID_QUANTITY")
    require_positive(price, "INVALID_PRICE")
    return quantity * price


def calculate_unrealized_pnl(position, price):
    """US35: market value less the remaining cost basis."""
    validate_position(position)
    require_positive(price, "INVALID_PRICE")
    if position.quantity == 0:
        return 0
    return calculate_market_value(position.quantity, price) - position.cost_basis


def calculate_portfolio_value(cash, positions, quotes):
    """US36: cash (reserved included once) plus the value of all holdings."""
    require_non_negative(cash, "INVALID_AMOUNT")
    holdings = 0
    for symbol, position in positions.items():
        validate_position(position)
        if position.quantity == 0:
            continue
        if symbol not in quotes:
            raise TradingError("MISSING_QUOTE")
        holdings += calculate_market_value(position.quantity, quotes[symbol].price)
    return {"cash": cash, "holdings": holdings, "equity": cash + holdings}


def calculate_return(start_value, end_value, net_cash_flow):
    """US46: period return in basis points, adjusted for deposits and withdrawals.

    Gain is end - start - net flow. The invested base is the starting value plus
    any positive net flow. The result is truncated toward zero.
    """
    require_non_negative(start_value, "INVALID_AMOUNT")
    require_non_negative(end_value, "INVALID_AMOUNT")
    if not is_int(net_cash_flow):
        raise TradingError("INVALID_AMOUNT")
    invested = start_value + max(net_cash_flow, 0)
    if invested == 0:
        raise TradingError("UNDEFINED_RETURN")
    gain = end_value - start_value - net_cash_flow
    if gain < 0:
        return -((-gain * 10_000) // invested)
    return gain * 10_000 // invested


def calculate_asset_allocation(cash, holdings):
    """US47: share of equity per stock and in cash, in basis points rounded down."""
    require_non_negative(cash, "INVALID_AMOUNT")
    for value in holdings.values():
        require_non_negative(value, "INVALID_AMOUNT")
    total = cash + sum(holdings.values())
    if total == 0:
        return {}
    allocation = {symbol: value * 10_000 // total
                  for symbol, value in sorted(holdings.items()) if value > 0}
    allocation["CASH"] = cash * 10_000 // total
    return allocation


def generate_transaction_report(transactions, username, kind=None, symbol=None,
                                start=None, end=None):
    """US48: one user's transactions matching the filters, with totals."""
    if kind is not None and kind not in TRANSACTION_KINDS:
        raise TradingError("INVALID_FILTER")
    if start is not None and end is not None and start > end:
        raise TradingError("INVALID_FILTER")
    rows = [t for t in transactions
            if t.username == username
            and (kind is None or t.kind == kind)
            and (symbol is None or t.symbol == symbol)
            and (start is None or t.timestamp >= start)
            and (end is None or t.timestamp <= end)]
    return {
        "rows": rows,
        "count": len(rows),
        "total_fees": sum(t.fee for t in rows),
        "realized_pnl": sum(t.realized_pnl for t in rows),
        "net_cash": sum(t.amount for t in rows),
    }
