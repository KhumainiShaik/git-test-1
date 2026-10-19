"""Data models, shared constants and the error convention.

Conventions used by every module:

* Money is an ``int`` number of pence, never a float.
* Time is an ``int`` count of simulated minutes since Monday 00:00 of week one.
* A rejected operation raises ``TradingError`` with a stable ``code`` and leaves
  the trading state exactly as it was.
"""
from dataclasses import dataclass, field

BUY, SELL = "BUY", "SELL"
MARKET, LIMIT = "MARKET", "LIMIT"
PENDING, EXECUTED, CANCELLED, EXPIRED = "PENDING", "EXECUTED", "CANCELLED", "EXPIRED"
SIDES = (BUY, SELL)
ORDER_TYPES = (MARKET, LIMIT)
STATUSES = (PENDING, EXECUTED, CANCELLED, EXPIRED)
TRANSACTION_KINDS = ("DEPOSIT", "WITHDRAWAL", BUY, SELL)

MAX_DEPOSIT = 100_000_000      # 1,000,000.00 per deposit
MAX_PRICE = 10_000_000         # 100,000.00 per share
MAX_QUANTITY = 100_000         # shares per order
FEE_BPS = 10                   # 0.10 % of gross value, rounded up
MIN_FEE = 100                  # 1.00, never more than the gross value
MAX_QUOTE_AGE = 60             # simulated minutes before a quote is stale
WATCHLIST_LIMIT = 20
MINUTES_PER_DAY = 1440
OPEN_MINUTE = 8 * 60           # 08:00
CLOSE_MINUTE = 16 * 60 + 30    # 16:30
START_TIME = 9 * 60            # the simulation starts on Monday at 09:00


class TradingError(Exception):
    """A business-rule rejection identified by a stable code."""

    def __init__(self, code, detail=""):
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code = code


def is_int(value):
    """True for integers, excluding booleans."""
    return isinstance(value, int) and not isinstance(value, bool)


def require_positive(value, code, maximum=None):
    """Reject anything that is not an integer in 1..maximum."""
    if not is_int(value) or value <= 0 or (maximum is not None and value > maximum):
        raise TradingError(code)


def require_non_negative(value, code):
    """Reject anything that is not an integer of zero or more."""
    if not is_int(value) or value < 0:
        raise TradingError(code)


def split_time(now):
    """Return (weekday, minute of day) for a simulated time. Monday is 0."""
    return (now // MINUTES_PER_DAY) % 7, now % MINUTES_PER_DAY


@dataclass
class Account:
    username: str
    salt: str
    password_hash: str
    cash: int = 0              # all cash owned, including reserved cash
    reserved_cash: int = 0     # held for pending buy orders
    active: bool = True

    @property
    def available_cash(self):
        return self.cash - self.reserved_cash


@dataclass
class Position:
    symbol: str
    quantity: int = 0
    reserved: int = 0          # held for pending sell orders
    cost_basis: int = 0        # total cost, including fees, of the shares held
    realized_pnl: int = 0

    @property
    def available(self):
        return self.quantity - self.reserved


@dataclass
class Quote:
    symbol: str
    price: int
    active: bool = True
    updated_at: int = START_TIME


@dataclass
class Order:
    order_id: int
    username: str
    symbol: str
    side: str
    order_type: str
    quantity: int
    limit_price: object = None
    status: str = PENDING
    reserved_cash: int = 0
    created_at: int = START_TIME
    expires_at: object = None
    executed_price: object = None


@dataclass
class Transaction:
    username: str
    kind: str                  # one of TRANSACTION_KINDS
    amount: int                # signed change in cash
    timestamp: int
    symbol: str = ""
    quantity: int = 0
    price: int = 0
    fee: int = 0
    realized_pnl: int = 0


@dataclass
class Alert:
    symbol: str
    condition: str
    threshold: int


@dataclass
class TradingState:
    """Everything the simulator persists. Account keys are lower-case usernames."""

    accounts: dict = field(default_factory=dict)      # username -> Account
    quotes: dict = field(default_factory=dict)        # symbol -> Quote
    history: dict = field(default_factory=dict)       # symbol -> [[time, price]]
    positions: dict = field(default_factory=dict)     # username -> symbol -> Position
    orders: dict = field(default_factory=dict)        # order id -> Order
    transactions: list = field(default_factory=list)
    watchlists: dict = field(default_factory=dict)    # username -> [symbol]
    alerts: dict = field(default_factory=dict)        # username -> [Alert]
    next_order_id: int = 1
    now: int = START_TIME

    def find_position(self, username, symbol):
        """Read a position without creating it."""
        return self.positions.get(username, {}).get(symbol) or Position(symbol)

    def position(self, username, symbol):
        """Return the stored position, creating an empty one if necessary."""
        held = self.positions.setdefault(username, {})
        return held.setdefault(symbol, Position(symbol))

    def replace_with(self, other):
        """Publish the contents of a fully updated draft in one step."""
        self.__dict__.update(other.__dict__)
