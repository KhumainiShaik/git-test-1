"""Small builders for trading states used by the tests."""
from functools import lru_cache

from smts import accounts
from smts.models import Account, Order, Position, Quote, TradingState

PASSWORD = "Passw0rd1"
SALT = "00" * 16
NOW = 600  # Monday 10:00, inside market hours
SATURDAY = 5 * 1440 + 600


@lru_cache(maxsize=None)
def password_hash(password=PASSWORD):
    return accounts._hash_password(password, SALT)


def account(name="alice", cash=0, reserved=0, active=True):
    return Account(name, SALT, password_hash(), cash, reserved, active)


def state(*users, now=NOW):
    """A market with ACME and BOLT trading at 10.00 and IDLE suspended."""
    result = TradingState(now=now)
    for symbol, active in (("ACME", True), ("BOLT", True), ("IDLE", False)):
        result.quotes[symbol] = Quote(symbol, 1000, active, now)
        result.history[symbol] = [[now, 1000]]
    for user in users:
        result.accounts[user.username] = user
    return result


def hold(trading, username, symbol, quantity, reserved=0, cost=0):
    trading.positions.setdefault(username, {})[symbol] = Position(
        symbol, quantity, reserved, cost)
    return trading


def pending(trading, order_id=1, username="alice", side="BUY", order_type="LIMIT",
            quantity=10, limit=1000, reserved=0, symbol="ACME", expires=None,
            status="PENDING", created=NOW):
    order = Order(order_id, username, symbol, side, order_type, quantity,
                  limit if order_type == "LIMIT" else None, status, reserved,
                  created, expires)
    trading.orders[order_id] = order
    trading.next_order_id = max(trading.next_order_id, order_id + 1)
    return order
