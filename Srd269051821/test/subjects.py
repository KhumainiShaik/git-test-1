"""Sai Ram Devarasetty subjects: market data, watchlists and analysis (12 stories)."""
import math
from fractions import Fraction

from smts import market
from smts.models import MAX_PRICE, Quote
from testing_support.builders import NOW, account, state
from testing_support.subject import Bool, Int, Subject, attempt, choice, rejected

FULL = [f"S{n:02d}" for n in range(20)]
ADD_LISTS = {"empty": [], "has ACME": ["ACME"], "nineteen": FULL[:19], "full": FULL}
REMOVE_LISTS = {"empty": [], "ACME only": ["ACME"], "ACME and BOLT": ["ACME", "BOLT"]}


# US04 ----------------------------------------------------------------------
def run_symbol(symbol):
    trading = state()
    result = attempt(trading, lambda: ("listed", market.validate_symbol(trading, symbol)))
    return result


def spec_symbol(symbol):
    if symbol is None:
        return "INVALID_SYMBOL"
    text = symbol.strip().upper()
    if not (1 <= len(text) <= 5 and text.isascii() and text.isalpha()):
        return "INVALID_SYMBOL"
    return ("listed", text) if text in ("ACME", "BOLT", "IDLE") else "UNKNOWN_SYMBOL"


# US05 ----------------------------------------------------------------------
def run_quote(symbol, price, status, updated):
    quote = Quote(symbol, price, status, updated)
    result = rejected(lambda: market.validate_quote(quote, NOW))
    return result if isinstance(result, str) else "VALID"


def spec_quote(symbol, price, status, updated):
    if not symbol.isalpha():
        return "INVALID_SYMBOL"
    if not 0 < price <= MAX_PRICE:
        return "INVALID_PRICE"
    if status not in (True, False):
        return "INVALID_STATUS"
    if updated < 0:
        return "INVALID_TIMESTAMP"
    return "FUTURE_QUOTE" if updated > NOW else "VALID"


# US06 ----------------------------------------------------------------------
def run_get_quote(symbol, age):
    trading = state()
    for quote in trading.quotes.values():
        quote.updated_at = NOW - age
    result = attempt(trading, lambda: market.get_quote(trading, symbol))
    return result if isinstance(result, str) else result.price


def spec_get_quote(symbol, age):
    if symbol == "ZZZZ":
        return "UNKNOWN_SYMBOL"
    if symbol == "IDLE":
        return "INACTIVE_STOCK"
    return "STALE_QUOTE" if age > 60 else 1000


# US16, US17 ----------------------------------------------------------------
def _watching(kind, names):
    trading = state(account()) if kind == "present" else state()
    trading.watchlists["alice"] = list(names)
    return trading


def run_watch(kind, symbol, existing):
    trading = _watching(kind, ADD_LISTS[existing])
    result = attempt(trading, lambda: market.add_watchlist_symbol(trading, "alice", symbol))
    return result if isinstance(result, str) else tuple(result)


def spec_watch(kind, symbol, existing):
    if kind == "missing":
        return "UNKNOWN_ACCOUNT"
    wanted = symbol.upper()
    if wanted == "ZZZZ":
        return "UNKNOWN_SYMBOL"
    if wanted in ADD_LISTS[existing]:
        return "DUPLICATE_SYMBOL"
    if existing == "full":
        return "WATCHLIST_FULL"
    return tuple(ADD_LISTS[existing] + [wanted])


def run_unwatch(kind, symbol, existing):
    trading = _watching(kind, REMOVE_LISTS[existing])
    result = attempt(trading, lambda: market.remove_watchlist_symbol(
        trading, "alice", symbol))
    return result if isinstance(result, str) else tuple(result)


def spec_unwatch(kind, symbol, existing):
    if kind == "missing":
        return "UNKNOWN_ACCOUNT"
    wanted = symbol.upper()
    if not wanted.isalpha():
        return "INVALID_SYMBOL"
    names = REMOVE_LISTS[existing]
    if wanted not in names:
        return "NOT_IN_WATCHLIST"
    return tuple(n for n in names if n != wanted)


# US18 ----------------------------------------------------------------------
def run_filter(use_min, minimum, use_max, maximum, active_only, sort_by, descending):
    quotes = [Quote("AAA", 300, True), Quote("BBB", 100, False)]
    result = rejected(lambda: market.filter_quotes(
        quotes, minimum if use_min else None, maximum if use_max else None,
        active_only, sort_by, bool(descending)))
    return result if isinstance(result, str) else tuple(q.symbol for q in result)


def spec_filter(use_min, minimum, use_max, maximum, active_only, sort_by, descending):
    if sort_by not in ("symbol", "price"):
        return "INVALID_SORT"
    low = minimum if use_min else None
    high = maximum if use_max else None
    if (use_min and low < 0) or (use_max and high < 0):
        return "INVALID_FILTER"
    if use_min and use_max and low > high:
        return "INVALID_FILTER"
    rows = [(name, price) for name, price, active in
            (("AAA", 300, True), ("BBB", 100, False))
            if (active or not active_only)
            and (low is None or price >= low) and (high is None or price <= high)]
    rows.sort(key=lambda r: r[1 if sort_by == "price" else 0], reverse=bool(descending))
    return tuple(name for name, _ in rows)


# US28 ----------------------------------------------------------------------
def run_session(weekday, minute):
    return rejected(lambda: market.classify_market_session(weekday, minute))


def spec_session(weekday, minute):
    if not (0 <= weekday <= 6 and 0 <= minute <= 1439):
        return "INVALID_TIME"
    if weekday > 4:
        return "WEEKEND"
    if minute <= 479:
        return "PRE_MARKET"
    return "OPEN" if minute <= 989 else "POST_MARKET"


# US29 ----------------------------------------------------------------------
def run_history(shape, t1, p1, t2, p2):
    history = {
        "two entries": lambda: [(t1, p1), (t2, p2)],
        "empty": lambda: [],
        "not a list": lambda: "history",
        "bad entry": lambda: [(t1, p1), (t2,)],
        "scalar entry": lambda: [7],
    }[shape]()
    return rejected(lambda: market.validate_price_history(history))


def spec_history(shape, t1, p1, t2, p2):
    if shape in ("not a list", "scalar entry"):
        return "INVALID_HISTORY"
    if shape == "empty":
        return 0
    if t1 < 0:
        return "INVALID_TIMESTAMP"
    if p1 <= 0:
        return "INVALID_PRICE"
    if shape == "bad entry":
        return "INVALID_HISTORY"
    if t2 < 0:
        return "INVALID_TIMESTAMP"
    if p2 <= 0:
        return "INVALID_PRICE"
    if t2 == t1:
        return "DUPLICATE_TIMESTAMP"
    return "OUT_OF_ORDER" if t2 < t1 else 2


# US30 ----------------------------------------------------------------------
def run_tick(symbol, price, timestamp):
    trading = state()
    for name, quote in trading.quotes.items():
        quote.updated_at = 500
        trading.history[name] = [[500, 1000]]
    result = attempt(trading, lambda: market.apply_price_tick(
        trading, symbol, price, timestamp))
    if isinstance(result, str):
        return result
    return result.price, len(trading.history[symbol])


def spec_tick(symbol, price, timestamp):
    if symbol == "ZZZZ":
        return "UNKNOWN_SYMBOL"
    if price <= 0:
        return "INVALID_PRICE"
    if timestamp > NOW:
        return "INVALID_TIMESTAMP"
    if symbol == "IDLE":
        return "INACTIVE_STOCK"
    return "OUTDATED_TICK" if timestamp <= 500 else (price, 2)


# US40, US41 ----------------------------------------------------------------
def run_change(old, new):
    return rejected(lambda: market.calculate_price_change(old, new))


def spec_change(old, new):
    if old <= 0:
        return "INVALID_BASELINE"
    if new <= 0:
        return "INVALID_PRICE"
    return math.trunc(Fraction((new - old) * 10_000, old))


def run_sma(p1, p2, p3, window):
    return rejected(lambda: market.calculate_sma([p1, p2, p3], window))


def spec_sma(p1, p2, p3, window):
    if window <= 0:
        return "INVALID_WINDOW"
    if window > 3:
        return "INSUFFICIENT_HISTORY"
    recent = [p1, p2, p3][-window:]
    if min(recent) <= 0:
        return "INVALID_PRICE"
    return math.floor(Fraction(sum(recent), window) + Fraction(1, 2))


# US42 ----------------------------------------------------------------------
def run_alert(condition, threshold, current, has_previous, previous):
    return rejected(lambda: market.evaluate_price_alert(
        condition, threshold, current, previous if has_previous else None))


def spec_alert(condition, threshold, current, has_previous, previous):
    if condition not in ("ABOVE", "BELOW", "CROSSES_ABOVE", "CROSSES_BELOW"):
        return "INVALID_ALERT"
    if threshold <= 0:
        return "INVALID_ALERT"
    if current <= 0:
        return "INVALID_PRICE"
    if condition == "ABOVE":
        return current >= threshold
    if condition == "BELOW":
        return current <= threshold
    if not has_previous:
        return False
    if previous <= 0:
        return "INVALID_PRICE"
    if condition == "CROSSES_ABOVE":
        return previous < threshold and current >= threshold
    return previous > threshold and current <= threshold


SUBJECTS = {
    "US04": Subject(
        "US04", market.validate_symbol,
        {"symbol": choice("ACME", " bolt ", "ZZZZ", "TOOLONG", "AB1", "", None)},
        run_symbol, spec_symbol, ("OK", "INVALID_SYMBOL", "UNKNOWN_SYMBOL")),
    "US05": Subject(
        "US05", market.validate_quote,
        {"symbol": choice("ACME", "A1"), "price": Int(-5, MAX_PRICE + 5),
         "status": choice(True, False, "yes"), "updated": Int(-5, 1200)},
        run_quote, spec_quote,
        ("VALID", "INVALID_SYMBOL", "INVALID_PRICE", "INVALID_STATUS",
         "INVALID_TIMESTAMP", "FUTURE_QUOTE")),
    "US06": Subject(
        "US06", market.get_quote,
        {"symbol": choice("ACME", "ZZZZ", "IDLE"), "age": Int(0, 200)},
        run_get_quote, spec_get_quote,
        ("OK", "UNKNOWN_SYMBOL", "INACTIVE_STOCK", "STALE_QUOTE")),
    "US16": Subject(
        "US16", market.add_watchlist_symbol,
        {"kind": choice("present", "missing"),
         "symbol": choice("ACME", "bolt", "ZZZZ"),
         "existing": choice(*ADD_LISTS)},
        run_watch, spec_watch,
        ("OK", "UNKNOWN_ACCOUNT", "UNKNOWN_SYMBOL", "DUPLICATE_SYMBOL",
         "WATCHLIST_FULL")),
    "US17": Subject(
        "US17", market.remove_watchlist_symbol,
        {"kind": choice("present", "missing"),
         "symbol": choice("ACME", "bolt", "ZZZZ", "A1"),
         "existing": choice(*REMOVE_LISTS)},
        run_unwatch, spec_unwatch,
        ("OK", "UNKNOWN_ACCOUNT", "INVALID_SYMBOL", "NOT_IN_WATCHLIST")),
    "US18": Subject(
        "US18", market.filter_quotes,
        {"use_min": Bool, "minimum": Int(-5, 400), "use_max": Bool,
         "maximum": Int(-5, 400), "active_only": Bool,
         "sort_by": choice("symbol", "price", "volume"), "descending": Bool},
        run_filter, spec_filter, ("OK", "INVALID_SORT", "INVALID_FILTER")),
    "US28": Subject(
        "US28", market.classify_market_session,
        {"weekday": Int(-2, 8), "minute": Int(-5, 1500)},
        run_session, spec_session,
        ("OPEN", "WEEKEND", "PRE_MARKET", "POST_MARKET", "INVALID_TIME")),
    "US29": Subject(
        "US29", market.validate_price_history,
        {"shape": choice("two entries", "empty", "not a list", "bad entry",
                         "scalar entry"),
         "t1": Int(-2, 50), "p1": Int(-2, 50), "t2": Int(-2, 50), "p2": Int(-2, 50)},
        run_history, spec_history,
        ("OK", "INVALID_HISTORY", "INVALID_TIMESTAMP", "INVALID_PRICE",
         "DUPLICATE_TIMESTAMP", "OUT_OF_ORDER")),
    "US30": Subject(
        "US30", market.apply_price_tick,
        {"symbol": choice("ACME", "ZZZZ", "IDLE"), "price": Int(-5, 2000),
         "timestamp": Int(400, 700)},
        run_tick, spec_tick,
        ("OK", "UNKNOWN_SYMBOL", "INVALID_PRICE", "INVALID_TIMESTAMP",
         "INACTIVE_STOCK", "OUTDATED_TICK")),
    "US40": Subject(
        "US40", market.calculate_price_change,
        {"old": Int(-5, 1000), "new": Int(-5, 2000)},
        run_change, spec_change, ("OK", "INVALID_BASELINE", "INVALID_PRICE")),
    "US41": Subject(
        "US41", market.calculate_sma,
        {"p1": Int(-2, 1000), "p2": Int(-2, 1000), "p3": Int(-2, 1000),
         "window": choice(0, 1, 2, 3, 4)},
        run_sma, spec_sma,
        ("OK", "INVALID_WINDOW", "INSUFFICIENT_HISTORY", "INVALID_PRICE")),
    "US42": Subject(
        "US42", market.evaluate_price_alert,
        {"condition": choice("ABOVE", "BELOW", "CROSSES_ABOVE", "CROSSES_BELOW",
                             "SIDEWAYS"),
         "threshold": Int(-2, 500), "current": Int(-2, 500),
         "has_previous": Bool, "previous": Int(-2, 500)},
        run_alert, spec_alert,
        ("TRUE", "FALSE", "INVALID_ALERT", "INVALID_PRICE")),
}
