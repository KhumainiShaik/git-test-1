"""Bhanu Sai Salveru: order validation, execution and lifecycle.

User stories US07-US09, US19-US21, US31-US33 and US43-US45.
"""
from copy import deepcopy

from .accounts import find_account, release_cash, reserve_cash
from .market import classify_market_session, get_quote, validate_symbol
from .models import (
    BUY, CANCELLED, EXECUTED, EXPIRED, FEE_BPS, LIMIT, MARKET, MAX_PRICE,
    MAX_QUANTITY, MIN_FEE, ORDER_TYPES, PENDING, SIDES, STATUSES, Order,
    TradingError, Transaction, is_int, require_positive, split_time,
)
from .portfolio import apply_buy_fill, apply_sell_fill, release_shares, reserve_shares


def validate_order(side, order_type, quantity, limit_price=None):
    """US07: check the inputs of a buy or sell order."""
    if side not in SIDES:
        raise TradingError("INVALID_SIDE")
    if order_type not in ORDER_TYPES:
        raise TradingError("INVALID_ORDER_TYPE")
    require_positive(quantity, "INVALID_QUANTITY", MAX_QUANTITY)
    if order_type == MARKET:
        if limit_price is not None:
            raise TradingError("UNEXPECTED_LIMIT_PRICE")
    else:
        require_positive(limit_price, "INVALID_PRICE", MAX_PRICE)
    return True


def calculate_order_value(quantity, price, side):
    """US08: gross value, fee and net total (cost of a buy, proceeds of a sale)."""
    require_positive(quantity, "INVALID_QUANTITY", MAX_QUANTITY)
    require_positive(price, "INVALID_PRICE", MAX_PRICE)
    if side not in SIDES:
        raise TradingError("INVALID_SIDE")
    gross = quantity * price
    fee = (gross * FEE_BPS + 9_999) // 10_000
    fee = min(gross, max(MIN_FEE, fee))
    total = gross + fee if side == BUY else gross - fee
    return {"gross": gross, "fee": fee, "total": total}


def check_order_eligibility(state, username, symbol, side, order_type, quantity,
                            limit_price=None):
    """US09: confirm account, market and assets allow the order; return its value."""
    validate_order(side, order_type, quantity, limit_price)
    account = find_account(state, username)
    if not account.active:
        raise TradingError("ACCOUNT_INACTIVE")
    cleaned = validate_symbol(state, symbol)
    if classify_market_session(*split_time(state.now)) != "OPEN":
        raise TradingError("MARKET_CLOSED")
    quote = get_quote(state, cleaned)
    price = quote.price if order_type == MARKET else limit_price
    value = calculate_order_value(quantity, price, side)
    if side == BUY:
        if value["total"] > account.available_cash:
            raise TradingError("INSUFFICIENT_FUNDS")
    elif quantity > state.find_position(account.username, cleaned).available:
        raise TradingError("INSUFFICIENT_SHARES")
    return value


def _new_order(state, username, symbol, side, order_type, quantity,
               limit_price=None, expires_at=None):
    order = Order(state.next_order_id, username, symbol, side, order_type, quantity,
                  limit_price, created_at=state.now, expires_at=expires_at)
    state.orders[order.order_id] = order
    state.next_order_id += 1
    return order


def _reserve(state, order, total):
    """Hold the cash or shares that a pending order will need."""
    if order.side == BUY:
        reserve_cash(state, order.username, total)
        order.reserved_cash = total
    else:
        reserve_shares(state.position(order.username, order.symbol), order.quantity)


def _release(state, order):
    """Return whatever a pending order was holding."""
    if order.side == BUY:
        release_cash(state, order.username, order.reserved_cash)
        order.reserved_cash = 0
    else:
        release_shares(state.position(order.username, order.symbol), order.quantity)


def _pending_order(state, order_id):
    order = state.orders.get(order_id)
    if order is None:
        raise TradingError("UNKNOWN_ORDER")
    if order.status != PENDING:
        raise TradingError("ORDER_NOT_PENDING")
    return order


def _owned_pending_order(state, username, order_id):
    order = state.orders.get(order_id)
    if order is not None and order.username != find_account(state, username).username:
        raise TradingError("NOT_ORDER_OWNER")
    return _pending_order(state, order_id)


def place_market_order(state, username, symbol, side, quantity):
    """US19: check and immediately execute an order at the current quote."""
    check_order_eligibility(state, username, symbol, side, MARKET, quantity)
    name = find_account(state, username).username
    quote = get_quote(state, symbol)
    draft = deepcopy(state)
    order = _new_order(draft, name, quote.symbol, side, MARKET, quantity)
    executed = execute_order(draft, order.order_id, quote.price)
    state.replace_with(draft)
    return executed


def place_limit_order(state, username, symbol, side, quantity, limit_price,
                      expires_at=None):
    """US20: record a pending limit order and reserve what it needs."""
    value = check_order_eligibility(
        state, username, symbol, side, LIMIT, quantity, limit_price)
    if expires_at is not None and (not is_int(expires_at) or expires_at <= state.now):
        raise TradingError("INVALID_EXPIRY")
    name = find_account(state, username).username
    order = _new_order(state, name, validate_symbol(state, symbol), side, LIMIT,
                       quantity, limit_price, expires_at)
    _reserve(state, order, value["total"])
    return order


def execute_order(state, order_id, price):
    """US21: fill a pending order completely; change everything or nothing."""
    order = _pending_order(state, order_id)
    require_positive(price, "INVALID_PRICE", MAX_PRICE)
    if order.order_type == LIMIT and not evaluate_limit_order(order, price):
        raise TradingError("PRICE_NOT_MET")
    draft = deepcopy(state)
    current = draft.orders[order_id]
    if current.order_type == LIMIT:
        _release(draft, current)
    value = calculate_order_value(current.quantity, price, current.side)
    account = find_account(draft, current.username)
    position = draft.position(current.username, current.symbol)
    if current.side == BUY:
        if value["total"] > account.available_cash:
            raise TradingError("INSUFFICIENT_FUNDS")
        apply_buy_fill(position, current.quantity, price, value["fee"])
        amount, realized = -value["total"], 0
    else:
        realized = apply_sell_fill(position, current.quantity, price, value["fee"])
        amount = value["total"]
    account.cash += amount
    draft.transactions.append(Transaction(
        current.username, current.side, amount, draft.now, current.symbol,
        current.quantity, price, value["fee"], realized))
    current.status = EXECUTED
    current.executed_price = price
    state.replace_with(draft)
    return current


def evaluate_limit_order(order, market_price):
    """US31: buy at or below the limit, sell at or above it."""
    if order.order_type != LIMIT:
        raise TradingError("NOT_LIMIT_ORDER")
    if order.status != PENDING:
        raise TradingError("ORDER_NOT_PENDING")
    require_positive(market_price, "INVALID_PRICE")
    if order.side == BUY:
        return bool(market_price <= order.limit_price)
    return bool(market_price >= order.limit_price)


def cancel_order(state, username, order_id):
    """US32: cancel the user's pending order and release its reservation."""
    order = _owned_pending_order(state, username, order_id)
    _release(state, order)
    order.status = CANCELLED
    return order


def process_pending_orders(state):
    """US33: expire overdue orders, then fill those the market now satisfies."""
    executed = []
    for order_id in sorted(state.orders):
        order = state.orders[order_id]
        if order.status != PENDING:
            continue
        if order.expires_at is not None and state.now >= order.expires_at:
            expire_order(state, order_id, state.now)
            continue
        if classify_market_session(*split_time(state.now)) != "OPEN":
            continue
        try:
            quote = get_quote(state, order.symbol)
            if evaluate_limit_order(order, quote.price):
                execute_order(state, order_id, quote.price)
                executed.append(order_id)
        except TradingError:
            continue  # the order stays pending with its reservation intact
    return executed


def expire_order(state, order_id, now):
    """US43: expire a pending order whose expiry time has arrived."""
    order = _pending_order(state, order_id)
    if order.expires_at is None or now < order.expires_at:
        raise TradingError("NOT_EXPIRED")
    _release(state, order)
    order.status = EXPIRED
    return order


def amend_limit_order(state, username, order_id, quantity=None, limit_price=None):
    """US44: change a pending order; on failure keep the order and its holds."""
    order = _owned_pending_order(state, username, order_id)
    new_quantity = order.quantity if quantity is None else quantity
    new_price = order.limit_price if limit_price is None else limit_price
    if new_quantity == order.quantity and new_price == order.limit_price:
        raise TradingError("NOTHING_TO_CHANGE")
    validate_order(order.side, order.order_type, new_quantity, new_price)
    draft = deepcopy(state)
    current = draft.orders[order_id]
    _release(draft, current)
    current.quantity, current.limit_price = new_quantity, new_price
    value = calculate_order_value(new_quantity, new_price, current.side)
    _reserve(draft, current, value["total"])
    state.replace_with(draft)
    return current


def filter_orders(orders, status=None, order_type=None, start=None, end=None):
    """US45: select orders by status, type and creation time."""
    if status is not None and status not in STATUSES:
        raise TradingError("INVALID_FILTER")
    if order_type is not None and order_type not in ORDER_TYPES:
        raise TradingError("INVALID_FILTER")
    if start is not None and end is not None and start > end:
        raise TradingError("INVALID_FILTER")
    return [o for o in orders
            if (status is None or o.status == status)
            and (order_type is None or o.order_type == order_type)
            and (start is None or o.created_at >= start)
            and (end is None or o.created_at <= end)]
