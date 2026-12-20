"""Sai Ram Devarasetty: quotes, watchlists, price history and analysis.

User stories US04-US06, US16-US18, US28-US30 and US40-US42.
"""
import re

from .accounts import find_account
from .models import (
    CLOSE_MINUTE, MAX_PRICE, MAX_QUOTE_AGE, MINUTES_PER_DAY, OPEN_MINUTE,
    WATCHLIST_LIMIT, TradingError, is_int, require_positive,
)

SYMBOL_PATTERN = re.compile(r"[A-Z]{1,5}")
ALERT_CONDITIONS = ("ABOVE", "BELOW", "CROSSES_ABOVE", "CROSSES_BELOW")
SORT_KEYS = {
    "symbol": lambda quote: quote.symbol,
    "price": lambda quote: (quote.price, quote.symbol),
}


def normalise_symbol(symbol):
    """Trim and upper-case a symbol, then check its 1-5 letter format."""
    if not isinstance(symbol, str):
        raise TradingError("INVALID_SYMBOL")
    cleaned = symbol.strip().upper()
    if not SYMBOL_PATTERN.fullmatch(cleaned):
        raise TradingError("INVALID_SYMBOL")
    return cleaned


def validate_symbol(state, symbol):
    """US04: return the catalogue form of a well-formed, listed symbol."""
    cleaned = normalise_symbol(symbol)
    if cleaned not in state.quotes:
        raise TradingError("UNKNOWN_SYMBOL")
    return cleaned


def validate_quote(quote, now):
    """US05: reject a quote with an impossible symbol, price, status or time."""
    normalise_symbol(quote.symbol)
    require_positive(quote.price, "INVALID_PRICE", MAX_PRICE)
    if not isinstance(quote.active, bool):
        raise TradingError("INVALID_STATUS")
    if not is_int(quote.updated_at) or quote.updated_at < 0:
        raise TradingError("INVALID_TIMESTAMP")
    if quote.updated_at > now:
        raise TradingError("FUTURE_QUOTE")
    return quote


def get_quote(state, symbol):
    """US06: return a tradable quote for a listed, active and recent stock."""
    cleaned = validate_symbol(state, symbol)
    quote = validate_quote(state.quotes[cleaned], state.now)
    if not quote.active:
        raise TradingError("INACTIVE_STOCK")
    if state.now - quote.updated_at > MAX_QUOTE_AGE:
        raise TradingError("STALE_QUOTE")
    return quote


def add_watchlist_symbol(state, username, symbol):
    """US16: add a listed stock to the user's watchlist once."""
    name = find_account(state, username).username
    cleaned = validate_symbol(state, symbol)
    watched = state.watchlists.get(name, [])
    if cleaned in watched:
        raise TradingError("DUPLICATE_SYMBOL")
    if len(watched) >= WATCHLIST_LIMIT:
        raise TradingError("WATCHLIST_FULL")
    state.watchlists[name] = watched + [cleaned]
    return list(state.watchlists[name])


def remove_watchlist_symbol(state, username, symbol):
    """US17: remove a stock that is on the user's watchlist."""
    name = find_account(state, username).username
    cleaned = normalise_symbol(symbol)
    watched = state.watchlists.get(name, [])
    if cleaned not in watched:
        raise TradingError("NOT_IN_WATCHLIST")
    state.watchlists[name] = [item for item in watched if item != cleaned]
    return list(state.watchlists[name])


def filter_quotes(quotes, min_price=None, max_price=None, active_only=True,
                  sort_by="symbol", descending=False):
    """US18: select quotes by price range and availability, then sort them."""
    if sort_by not in SORT_KEYS:
        raise TradingError("INVALID_SORT")
    for bound in (min_price, max_price):
        if bound is not None and (not is_int(bound) or bound < 0):
            raise TradingError("INVALID_FILTER")
    if min_price is not None and max_price is not None and min_price > max_price:
        raise TradingError("INVALID_FILTER")
    rows = [q for q in quotes
            if (not active_only or q.active)
            and (min_price is None or q.price >= min_price)
            and (max_price is None or q.price <= max_price)]
    return sorted(rows, key=SORT_KEYS[sort_by], reverse=descending)


def classify_market_session(weekday, minute):
    """US28: name the simulated session for a weekday (Monday=0) and minute."""
    if not is_int(weekday) or not 0 <= weekday <= 6:
        raise TradingError("INVALID_TIME")
    if not is_int(minute) or not 0 <= minute < MINUTES_PER_DAY:
        raise TradingError("INVALID_TIME")
    if weekday >= 5:
        return "WEEKEND"
    if minute < OPEN_MINUTE:
        return "PRE_MARKET"
    if minute >= CLOSE_MINUTE:
        return "POST_MARKET"
    return "OPEN"


def validate_price_history(history):
    """US29: require strictly increasing (time, price) pairs; return the count."""
    if not isinstance(history, (list, tuple)):
        raise TradingError("INVALID_HISTORY")
    previous = -1
    for entry in history:
        if not isinstance(entry, (list, tuple)) or len(entry) != 2:
            raise TradingError("INVALID_HISTORY")
        timestamp, price = entry
        if not is_int(timestamp) or timestamp < 0:
            raise TradingError("INVALID_TIMESTAMP")
        require_positive(price, "INVALID_PRICE", MAX_PRICE)
        if timestamp == previous:
            raise TradingError("DUPLICATE_TIMESTAMP")
        if timestamp < previous:
            raise TradingError("OUT_OF_ORDER")
        previous = timestamp
    return len(history)


def apply_price_tick(state, symbol, price, timestamp):
    """US30: record a newer price for an active stock."""
    cleaned = validate_symbol(state, symbol)
    require_positive(price, "INVALID_PRICE", MAX_PRICE)
    if not is_int(timestamp) or timestamp > state.now:
        raise TradingError("INVALID_TIMESTAMP")
    quote = state.quotes[cleaned]
    if not quote.active:
        raise TradingError("INACTIVE_STOCK")
    if timestamp <= quote.updated_at:
        raise TradingError("OUTDATED_TICK")
    quote.price = price
    quote.updated_at = timestamp
    state.history.setdefault(cleaned, []).append([timestamp, price])
    return quote


def calculate_price_change(old_price, new_price):
    """US40: change in basis points (100 = 1 %), truncated toward zero."""
    require_positive(old_price, "INVALID_BASELINE")
    require_positive(new_price, "INVALID_PRICE")
    difference = new_price - old_price
    if difference < 0:
        return -((-difference * 10_000) // old_price)
    return difference * 10_000 // old_price


def calculate_sma(prices, window):
    """US41: mean of the last ``window`` prices, rounded half up to a penny."""
    require_positive(window, "INVALID_WINDOW")
    if len(prices) < window:
        raise TradingError("INSUFFICIENT_HISTORY")
    recent = list(prices)[len(prices) - window:]
    for price in recent:
        require_positive(price, "INVALID_PRICE")
    return (2 * sum(recent) + window) // (2 * window)


def evaluate_price_alert(condition, threshold, current_price, previous_price=None):
    """US42: decide whether an alert fires. Crossing alerts need a previous price."""
    if condition not in ALERT_CONDITIONS:
        raise TradingError("INVALID_ALERT")
    require_positive(threshold, "INVALID_ALERT")
    require_positive(current_price, "INVALID_PRICE")
    if condition == "ABOVE":
        return bool(current_price >= threshold)
    if condition == "BELOW":
        return bool(current_price <= threshold)
    if previous_price is None:
        return False
    require_positive(previous_price, "INVALID_PRICE")
    if condition == "CROSSES_ABOVE":
        return bool(previous_price < threshold <= current_price)
    return bool(current_price <= threshold < previous_price)
