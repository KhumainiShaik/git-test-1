"""Bhanu Sai Salveru subjects: order validation, execution and lifecycle (12 stories)."""
import math
from fractions import Fraction

from smts import orders
from smts.models import MAX_PRICE, MAX_QUANTITY, Order
from testing_support.builders import NOW, SATURDAY, account, hold, pending, state
from testing_support.subject import Bool, Int, Subject, attempt, choice, rejected

SIDE = choice("BUY", "SELL")


def _fee(gross):
    """0.10 % rounded up, at least 100p, never more than the gross value."""
    return min(gross, max(100, math.ceil(Fraction(gross, 1000))))


def _cost(quantity, price):
    return quantity * price + _fee(quantity * price)


def _pending_buy_or_sell(side, order_type="LIMIT", status="PENDING", owner="alice",
                         free=0, shares=10):
    """Order 1 for 10 ACME at 10.00 with the matching reservation in place."""
    live = status == "PENDING" and order_type == "LIMIT"
    held = 10_100 if live and side == "BUY" else 0
    users = [account(cash=free + held, reserved=held) if owner == "alice"
             else account(cash=free)]
    users.append(account("bob", cash=held if owner == "bob" else 0,
                         reserved=held if owner == "bob" else 0))
    trading = state(*users)
    if side == "SELL":
        hold(trading, owner, "ACME", shares, reserved=10 if live else 0, cost=9_000)
    pending(trading, 1, owner, side, order_type, reserved=held, status=status)
    return trading


def _holds(trading, name="alice"):
    return (trading.accounts[name].reserved_cash,
            trading.find_position(name, "ACME").reserved)


# US07, US08 ----------------------------------------------------------------
def run_validate(side, order_type, quantity, has_limit, limit):
    result = rejected(lambda: orders.validate_order(
        side, order_type, quantity, limit if has_limit else None))
    return "VALID" if result is True else result


def spec_validate(side, order_type, quantity, has_limit, limit):
    if side not in ("BUY", "SELL"):
        return "INVALID_SIDE"
    if order_type not in ("MARKET", "LIMIT"):
        return "INVALID_ORDER_TYPE"
    if not 0 < quantity <= MAX_QUANTITY:
        return "INVALID_QUANTITY"
    if order_type == "MARKET":
        return "UNEXPECTED_LIMIT_PRICE" if has_limit else "VALID"
    return "VALID" if has_limit and 0 < limit <= MAX_PRICE else "INVALID_PRICE"


def run_value(quantity, price, side):
    result = rejected(lambda: orders.calculate_order_value(quantity, price, side))
    return result if isinstance(result, str) else result["total"]


def spec_value(quantity, price, side):
    if not 0 < quantity <= MAX_QUANTITY:
        return "INVALID_QUANTITY"
    if not 0 < price <= MAX_PRICE:
        return "INVALID_PRICE"
    if side not in ("BUY", "SELL"):
        return "INVALID_SIDE"
    gross = quantity * price
    return gross + _fee(gross) if side == "BUY" else gross - _fee(gross)


# US09 ----------------------------------------------------------------------
def run_eligibility(kind, symbol, side, quantity, cash, shares, is_open):
    users = [] if kind == "missing" else [account(cash=cash, active=kind == "active")]
    trading = state(*users, now=NOW if is_open else SATURDAY)
    hold(trading, "alice", "ACME", shares)
    result = attempt(trading, lambda: orders.check_order_eligibility(
        trading, "alice", symbol, side, "MARKET", quantity))
    return result if isinstance(result, str) else result["total"]


def spec_eligibility(kind, symbol, side, quantity, cash, shares, is_open):
    if quantity <= 0:
        return "INVALID_QUANTITY"
    if kind == "missing":
        return "UNKNOWN_ACCOUNT"
    if kind == "inactive":
        return "ACCOUNT_INACTIVE"
    if symbol == "ZZZZ":
        return "UNKNOWN_SYMBOL"
    if not is_open:
        return "MARKET_CLOSED"
    if symbol == "IDLE":
        return "INACTIVE_STOCK"
    gross = quantity * 1000
    total = gross + _fee(gross) if side == "BUY" else gross - _fee(gross)
    if side == "BUY" and total > cash:
        return "INSUFFICIENT_FUNDS"
    if side == "SELL" and quantity > shares:
        return "INSUFFICIENT_SHARES"
    return total


# US19, US20 ----------------------------------------------------------------
def run_market_order(side, quantity, cash, shares):
    trading = state(account(cash=cash))
    hold(trading, "alice", "ACME", shares)
    result = attempt(trading, lambda: orders.place_market_order(
        trading, "alice", "ACME", side, quantity))
    if isinstance(result, str):
        return result
    assert result.status == "EXECUTED"
    return (trading.accounts["alice"].cash,
            trading.find_position("alice", "ACME").quantity)


def spec_market_order(side, quantity, cash, shares):
    if quantity <= 0:
        return "INVALID_QUANTITY"
    gross = quantity * 1000
    if side == "BUY":
        total = gross + _fee(gross)
        return "INSUFFICIENT_FUNDS" if total > cash else (cash - total, shares + quantity)
    if quantity > shares:
        return "INSUFFICIENT_SHARES"
    return cash + gross - _fee(gross), shares - quantity


def run_limit_order(side, quantity, limit, cash, shares, expiry):
    trading = state(account(cash=cash))
    hold(trading, "alice", "ACME", shares)
    expires = {None: None, "later": NOW + 60, "past": NOW, "text": "soon"}[expiry]
    result = attempt(trading, lambda: orders.place_limit_order(
        trading, "alice", "ACME", side, quantity, limit, expires))
    return result if isinstance(result, str) else _holds(trading)


def spec_limit_order(side, quantity, limit, cash, shares, expiry):
    if quantity <= 0:
        return "INVALID_QUANTITY"
    if limit <= 0:
        return "INVALID_PRICE"
    if side == "BUY" and _cost(quantity, limit) > cash:
        return "INSUFFICIENT_FUNDS"
    if side == "SELL" and quantity > shares:
        return "INSUFFICIENT_SHARES"
    if expiry in ("past", "text"):
        return "INVALID_EXPIRY"
    return (_cost(quantity, limit), 0) if side == "BUY" else (0, quantity)


# US21 ----------------------------------------------------------------------
def run_execute(status, order_type, side, price, free):
    if status == "missing":
        trading = state(account(cash=free))
    else:
        trading = _pending_buy_or_sell(side, order_type, status, free=free)
    result = attempt(trading, lambda: orders.execute_order(trading, 1, price))
    if isinstance(result, str):
        return result
    assert _holds(trading) == (0, 0)
    return (trading.accounts["alice"].cash,
            trading.find_position("alice", "ACME").quantity)


def spec_execute(status, order_type, side, price, free):
    if status == "missing":
        return "UNKNOWN_ORDER"
    if status == "EXECUTED":
        return "ORDER_NOT_PENDING"
    if price <= 0:
        return "INVALID_PRICE"
    limit = order_type == "LIMIT"
    if limit and ((side == "BUY" and price > 1000) or (side == "SELL" and price < 1000)):
        return "PRICE_NOT_MET"
    gross = 10 * price
    if side == "SELL":
        return free + gross - _fee(gross), 0
    owned = free + (10_100 if limit else 0)
    total = gross + _fee(gross)
    return "INSUFFICIENT_FUNDS" if total > owned else (owned - total, 10)


# US31 ----------------------------------------------------------------------
def run_evaluate(order_type, status, side, limit, price):
    order = Order(1, "alice", "ACME", side, order_type, 10, limit, status)
    return rejected(lambda: orders.evaluate_limit_order(order, price))


def spec_evaluate(order_type, status, side, limit, price):
    if order_type != "LIMIT":
        return "NOT_LIMIT_ORDER"
    if status != "PENDING":
        return "ORDER_NOT_PENDING"
    if price <= 0:
        return "INVALID_PRICE"
    return price <= limit if side == "BUY" else price >= limit


# US32, US43 ----------------------------------------------------------------
def run_cancel(target, side):
    owner = "bob" if target == "other user" else "alice"
    status = "EXECUTED" if target == "executed" else "PENDING"
    trading = _pending_buy_or_sell(side, status=status, owner=owner)
    number = 99 if target == "missing" else 1
    result = attempt(trading, lambda: orders.cancel_order(trading, "alice", number))
    return result if isinstance(result, str) else _holds(trading)


def spec_cancel(target, side):
    return {"own": (0, 0), "other user": "NOT_ORDER_OWNER",
            "missing": "UNKNOWN_ORDER", "executed": "ORDER_NOT_PENDING"}[target]


def run_expire(status, side, has_expiry, expires, now):
    trading = _pending_buy_or_sell(
        side, status="CANCELLED" if status == "CANCELLED" else "PENDING")
    trading.orders[1].expires_at = expires if has_expiry else None
    number = 99 if status == "missing" else 1
    result = attempt(trading, lambda: orders.expire_order(trading, number, now))
    return result if isinstance(result, str) else _holds(trading)


def spec_expire(status, side, has_expiry, expires, now):
    if status == "missing":
        return "UNKNOWN_ORDER"
    if status == "CANCELLED":
        return "ORDER_NOT_PENDING"
    return (0, 0) if has_expiry and now >= expires else "NOT_EXPIRED"


# US33 ----------------------------------------------------------------------
def run_process(side, limit, price, is_open, expired, suspended):
    now = NOW if is_open else SATURDAY
    held = 10 * limit + 100 if side == "BUY" else 0
    trading = state(account(cash=held + 5_000, reserved=held), now=now)
    if side == "SELL":
        hold(trading, "alice", "ACME", 10, reserved=10, cost=9_000)
    pending(trading, 1, side=side, limit=limit, reserved=held,
            expires=now if expired else now + 100)
    pending(trading, 2, status="CANCELLED")
    hold(trading, "alice", "BOLT", 1, reserved=1)
    pending(trading, 3, side="SELL", quantity=1, limit=999_999, symbol="BOLT")
    trading.quotes["ACME"].price = price
    trading.quotes["ACME"].active = not suspended
    executed = orders.process_pending_orders(trading)
    status = trading.orders[1].status
    assert executed == ([1] if status == "EXECUTED" else [])
    assert _holds(trading) == ((0, 0) if status != "PENDING" else
                               (held, 10 if side == "SELL" else 0))
    return status


def spec_process(side, limit, price, is_open, expired, suspended):
    if expired:
        return "EXPIRED"
    if not is_open or suspended:
        return "PENDING"
    met = price <= limit if side == "BUY" else price >= limit
    return "EXECUTED" if met else "PENDING"


# US44 ----------------------------------------------------------------------
def run_amend(target, side, change_quantity, quantity, change_price, price, free):
    owner = "bob" if target == "other user" else "alice"
    trading = _pending_buy_or_sell(side, owner=owner, free=free, shares=20)
    number = 99 if target == "missing" else 1
    result = attempt(trading, lambda: orders.amend_limit_order(
        trading, "alice", number, quantity if change_quantity else None,
        price if change_price else None))
    if isinstance(result, str):
        return result
    return (result.quantity, result.limit_price) + _holds(trading)


def spec_amend(target, side, change_quantity, quantity, change_price, price, free):
    if target != "own":
        return "UNKNOWN_ORDER" if target == "missing" else "NOT_ORDER_OWNER"
    new_quantity = quantity if change_quantity else 10
    new_price = price if change_price else 1000
    if (new_quantity, new_price) == (10, 1000):
        return "NOTHING_TO_CHANGE"
    if new_quantity <= 0:
        return "INVALID_QUANTITY"
    if new_price <= 0:
        return "INVALID_PRICE"
    if side == "SELL":
        return ("INSUFFICIENT_SHARES" if new_quantity > 20
                else (new_quantity, new_price, 0, new_quantity))
    total = _cost(new_quantity, new_price)
    return ("INSUFFICIENT_FUNDS" if total > free + 10_100
            else (new_quantity, new_price, total, 0))


# US45 ----------------------------------------------------------------------
def run_filter_orders(status, order_type, use_start, start, use_end, end):
    rows = [Order(1, "alice", "ACME", "BUY", "LIMIT", 1, 10, "PENDING", created_at=10),
            Order(2, "alice", "ACME", "BUY", "MARKET", 1, None, "CANCELLED",
                  created_at=30)]
    result = rejected(lambda: orders.filter_orders(
        rows, status, order_type, start if use_start else None,
        end if use_end else None))
    return result if isinstance(result, str) else tuple(o.order_id for o in result)


def spec_filter_orders(status, order_type, use_start, start, use_end, end):
    if status == "LOST" or order_type == "STOP" or (use_start and use_end and start > end):
        return "INVALID_FILTER"
    return tuple(
        number for number, state_, kind, time in
        ((1, "PENDING", "LIMIT", 10), (2, "CANCELLED", "MARKET", 30))
        if status in (None, state_) and order_type in (None, kind)
        and (not use_start or time >= start) and (not use_end or time <= end))


SUBJECTS = {
    "US07": Subject(
        "US07", orders.validate_order,
        {"side": choice("BUY", "SELL", "HOLD"),
         "order_type": choice("MARKET", "LIMIT", "STOP"),
         "quantity": Int(-3, MAX_QUANTITY + 3), "has_limit": Bool,
         "limit": Int(-3, MAX_PRICE + 3)},
        run_validate, spec_validate,
        ("VALID", "INVALID_SIDE", "INVALID_ORDER_TYPE", "INVALID_QUANTITY",
         "UNEXPECTED_LIMIT_PRICE", "INVALID_PRICE")),
    "US08": Subject(
        "US08", orders.calculate_order_value,
        {"quantity": Int(-2, MAX_QUANTITY + 2), "price": Int(-2, 20_000),
         "side": choice("BUY", "SELL", "HOLD")},
        run_value, spec_value,
        ("OK", "INVALID_QUANTITY", "INVALID_PRICE", "INVALID_SIDE")),
    "US09": Subject(
        "US09", orders.check_order_eligibility,
        {"kind": choice("active", "inactive", "missing"),
         "symbol": choice("ACME", "ZZZZ", "IDLE"), "side": SIDE,
         "quantity": Int(-2, 100), "cash": Int(0, 200_000),
         "shares": Int(0, 100), "is_open": Bool},
        run_eligibility, spec_eligibility,
        ("OK", "INVALID_QUANTITY", "UNKNOWN_ACCOUNT", "ACCOUNT_INACTIVE",
         "UNKNOWN_SYMBOL", "MARKET_CLOSED", "INACTIVE_STOCK",
         "INSUFFICIENT_FUNDS", "INSUFFICIENT_SHARES")),
    "US19": Subject(
        "US19", orders.place_market_order,
        {"side": SIDE, "quantity": Int(-2, 50), "cash": Int(0, 60_000),
         "shares": Int(0, 60)},
        run_market_order, spec_market_order,
        ("OK", "INVALID_QUANTITY", "INSUFFICIENT_FUNDS", "INSUFFICIENT_SHARES")),
    "US20": Subject(
        "US20", orders.place_limit_order,
        {"side": SIDE, "quantity": Int(-2, 50), "limit": Int(-2, 1500),
         "cash": Int(0, 80_000), "shares": Int(0, 60),
         "expiry": choice(None, "later", "past", "text")},
        run_limit_order, spec_limit_order,
        ("OK", "INVALID_QUANTITY", "INVALID_PRICE", "INSUFFICIENT_FUNDS",
         "INSUFFICIENT_SHARES", "INVALID_EXPIRY")),
    "US21": Subject(
        "US21", orders.execute_order,
        {"status": choice("PENDING", "EXECUTED", "missing"),
         "order_type": choice("LIMIT", "MARKET"), "side": SIDE,
         "price": Int(-2, 2000), "free": Int(0, 30_000)},
        run_execute, spec_execute,
        ("OK", "UNKNOWN_ORDER", "ORDER_NOT_PENDING", "INVALID_PRICE",
         "PRICE_NOT_MET", "INSUFFICIENT_FUNDS")),
    "US31": Subject(
        "US31", orders.evaluate_limit_order,
        {"order_type": choice("LIMIT", "MARKET"),
         "status": choice("PENDING", "CANCELLED"), "side": SIDE,
         "limit": Int(1, 1000), "price": Int(-2, 1000)},
        run_evaluate, spec_evaluate,
        ("TRUE", "FALSE", "NOT_LIMIT_ORDER", "ORDER_NOT_PENDING", "INVALID_PRICE")),
    "US32": Subject(
        "US32", orders.cancel_order,
        {"target": choice("own", "other user", "missing", "executed"), "side": SIDE},
        run_cancel, spec_cancel,
        ("OK", "NOT_ORDER_OWNER", "UNKNOWN_ORDER", "ORDER_NOT_PENDING")),
    "US33": Subject(
        "US33", orders.process_pending_orders,
        {"side": SIDE, "limit": Int(500, 1500), "price": Int(500, 1500),
         "is_open": Bool, "expired": Bool, "suspended": Bool},
        run_process, spec_process, ("EXECUTED", "PENDING", "EXPIRED")),
    "US43": Subject(
        "US43", orders.expire_order,
        {"status": choice("PENDING", "CANCELLED", "missing"), "side": SIDE,
         "has_expiry": Bool, "expires": Int(0, 1000), "now": Int(0, 1000)},
        run_expire, spec_expire,
        ("OK", "UNKNOWN_ORDER", "ORDER_NOT_PENDING", "NOT_EXPIRED")),
    "US44": Subject(
        "US44", orders.amend_limit_order,
        {"target": choice("own", "other user", "missing"), "side": SIDE,
         "change_quantity": Bool, "quantity": Int(-2, 50),
         "change_price": Bool, "price": Int(-2, 2000), "free": Int(0, 60_000)},
        run_amend, spec_amend,
        ("OK", "UNKNOWN_ORDER", "NOT_ORDER_OWNER", "NOTHING_TO_CHANGE",
         "INVALID_QUANTITY", "INVALID_PRICE", "INSUFFICIENT_FUNDS",
         "INSUFFICIENT_SHARES")),
    "US45": Subject(
        "US45", orders.filter_orders,
        {"status": choice(None, "PENDING", "CANCELLED", "LOST"),
         "order_type": choice(None, "LIMIT", "MARKET", "STOP"),
         "use_start": Bool, "start": Int(0, 40), "use_end": Bool, "end": Int(0, 40)},
        run_filter_orders, spec_filter_orders, ("OK", "INVALID_FILTER")),
}
