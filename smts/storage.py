"""Mokshagna Reddy Inukollu: validating, loading and saving the JSON trading state.

User stories US25-US27.
"""
import json
import os
from dataclasses import asdict
from pathlib import Path
from tempfile import NamedTemporaryFile

from .market import validate_price_history, validate_quote
from .models import (
    BUY, PENDING, SELL, START_TIME, STATUSES, Account, Alert, Order, Position,
    Quote, TradingError, TradingState, Transaction, require_non_negative,
)
from .orders import validate_order
from .portfolio import validate_position

FORMAT = "smts-v1"
INITIAL_STOCKS = Path(__file__).resolve().parent.parent / "data" / "initial_stocks.json"
SECTIONS = {
    "accounts": dict, "quotes": dict, "history": dict, "positions": dict,
    "orders": dict, "transactions": list, "watchlists": dict, "alerts": dict,
}


def default_state(stocks_path=INITIAL_STOCKS):
    """A fresh market with no accounts, listed from the initial stock file."""
    state = TradingState()
    for row in json.loads(Path(stocks_path).read_text(encoding="utf-8")):
        quote = Quote(row["symbol"], row["price"], row.get("active", True), START_TIME)
        state.quotes[quote.symbol] = quote
        state.history[quote.symbol] = [[START_TIME, quote.price]]
    return state


def to_dict(state):
    """Turn the state into JSON-compatible data."""
    data = asdict(state)
    data["orders"] = {str(number): order for number, order in data["orders"].items()}
    data["format"] = FORMAT
    return data


def from_dict(data):
    """Rebuild model objects. Unknown or missing fields raise an error."""
    return TradingState(
        accounts={k: Account(**v) for k, v in data["accounts"].items()},
        quotes={k: Quote(**v) for k, v in data["quotes"].items()},
        history=data["history"],
        positions={user: {s: Position(**p) for s, p in held.items()}
                   for user, held in data["positions"].items()},
        orders={int(k): Order(**v) for k, v in data["orders"].items()},
        transactions=[Transaction(**t) for t in data["transactions"]],
        watchlists=data["watchlists"],
        alerts={user: [Alert(**a) for a in rows]
                for user, rows in data["alerts"].items()},
        next_order_id=data["next_order_id"],
        now=data["now"],
    )


def _ensure(condition, detail):
    if not condition:
        raise TradingError("INVALID_STATE", detail)


def _check_accounts(state):
    for name, account in state.accounts.items():
        _ensure(name == account.username, "account key")
        require_non_negative(account.cash, "INVALID_AMOUNT")
        require_non_negative(account.reserved_cash, "INVALID_AMOUNT")
        _ensure(account.reserved_cash <= account.cash, "reserved exceeds cash")
        pending = sum(o.reserved_cash for o in state.orders.values()
                      if o.username == name and o.status == PENDING and o.side == BUY)
        _ensure(pending == account.reserved_cash, "cash reservation mismatch")


def _check_market(state):
    for symbol, quote in state.quotes.items():
        _ensure(symbol == quote.symbol, "quote key")
        validate_quote(quote, state.now)
    for symbol, rows in state.history.items():
        _ensure(symbol in state.quotes, "history for unlisted stock")
        validate_price_history(rows)


def _check_positions(state):
    for user, held in state.positions.items():
        _ensure(user in state.accounts, "position without account")
        for symbol, position in held.items():
            _ensure(symbol == position.symbol and symbol in state.quotes, "position key")
            validate_position(position)
            selling = sum(o.quantity for o in state.orders.values()
                          if o.username == user and o.symbol == symbol
                          and o.status == PENDING and o.side == SELL)
            _ensure(selling == position.reserved, "share reservation mismatch")


def _check_orders(state):
    for number, order in state.orders.items():
        _ensure(number == order.order_id and number < state.next_order_id, "order id")
        _ensure(order.username in state.accounts, "order without account")
        _ensure(order.symbol in state.quotes, "order for unlisted stock")
        _ensure(order.status in STATUSES, "order status")
        validate_order(order.side, order.order_type, order.quantity, order.limit_price)


def validate_state(data):
    """US25: check serialised data completely and return the state it describes."""
    _ensure(isinstance(data, dict) and data.get("format") == FORMAT, "format")
    for name, kind in SECTIONS.items():
        _ensure(isinstance(data.get(name), kind), name)
    try:
        state = from_dict(data)
        require_non_negative(state.now, "INVALID_TIMESTAMP")
        require_non_negative(state.next_order_id, "INVALID_ORDER_ID")
        _check_market(state)
        _check_orders(state)
        _check_accounts(state)
        _check_positions(state)
    except TradingError as error:
        raise TradingError("INVALID_STATE", str(error)) from error
    except (AttributeError, KeyError, TypeError, ValueError) as error:
        raise TradingError("INVALID_STATE", f"malformed record: {error}") from error
    return state


def load_state(path, factory=default_state):
    """US26: restore a saved state; a missing file gives a fresh one."""
    path = Path(path)
    if not path.exists():
        return factory()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as error:
        raise TradingError("STORAGE_ERROR", str(error)) from error
    except ValueError as error:  # bad JSON or bytes that are not UTF-8
        raise TradingError("CORRUPTED_STATE", str(error)) from error
    return validate_state(data)


def save_state(state, path):
    """US27: validate, write a temporary file, then replace the target atomically."""
    data = to_dict(state)
    validate_state(data)
    path = Path(path)
    temporary = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile("w", encoding="utf-8", dir=path.parent,
                                suffix=".tmp", delete=False) as handle:
            temporary = Path(handle.name)
            json.dump(data, handle, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    except OSError as error:
        raise TradingError("STORAGE_ERROR", str(error)) from error
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return path
