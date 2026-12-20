"""Mokshagna Reddy Inukollu: registration, authentication and virtual cash.

User stories US01-US03, US13-US15 and US37-US39.
"""
import hashlib
import hmac
import re
import secrets

from .models import (
    MAX_DEPOSIT, PENDING, Account, TradingError, Transaction, require_positive,
)

USERNAME_PATTERN = re.compile(r"[A-Za-z0-9_]{3,20}")
HASH_ROUNDS = 20_000  # PBKDF2 rounds; sized for a classroom simulator


def _hash_password(password, salt):
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), HASH_ROUNDS).hex()


def _is_strong(password):
    """8-64 characters containing at least one letter and one digit."""
    if not isinstance(password, str) or not 8 <= len(password) <= 64:
        return False
    return any(c.isalpha() for c in password) and any(c.isdigit() for c in password)


def find_account(state, username):
    """Look up an account by name, ignoring case."""
    key = username.lower() if isinstance(username, str) else None
    account = state.accounts.get(key)
    if account is None:
        raise TradingError("UNKNOWN_ACCOUNT")
    return account


def _active_account(state, username):
    account = find_account(state, username)
    if not account.active:
        raise TradingError("ACCOUNT_INACTIVE")
    return account


def register_account(state, username, password):
    """US01: create an account with a unique username and a strong password."""
    if not isinstance(username, str) or not USERNAME_PATTERN.fullmatch(username):
        raise TradingError("INVALID_USERNAME")
    key = username.lower()
    if key in state.accounts:
        raise TradingError("USERNAME_TAKEN")
    if not _is_strong(password):
        raise TradingError("WEAK_PASSWORD")
    salt = secrets.token_hex(16)
    account = Account(key, salt, _hash_password(password, salt))
    state.accounts[key] = account
    return account


def authenticate_user(state, username, password):
    """US02: return the account for valid credentials of an active user."""
    key = username.lower() if isinstance(username, str) else None
    account = state.accounts.get(key)
    if account is None or not isinstance(password, str):
        raise TradingError("INVALID_CREDENTIALS")
    attempt = _hash_password(password, account.salt)
    if not hmac.compare_digest(account.password_hash, attempt):
        raise TradingError("INVALID_CREDENTIALS")
    if not account.active:
        raise TradingError("ACCOUNT_INACTIVE")
    return account


def deposit_cash(state, username, amount):
    """US03: add virtual cash and return the new balance."""
    account = _active_account(state, username)
    require_positive(amount, "INVALID_AMOUNT")
    if amount > MAX_DEPOSIT:
        raise TradingError("LIMIT_EXCEEDED")
    account.cash += amount
    state.transactions.append(
        Transaction(account.username, "DEPOSIT", amount, state.now))
    return account.cash


def withdraw_cash(state, username, amount):
    """US13: remove unreserved cash and return the new balance."""
    account = _active_account(state, username)
    require_positive(amount, "INVALID_AMOUNT")
    if amount > account.available_cash:
        raise TradingError("INSUFFICIENT_FUNDS")
    account.cash -= amount
    state.transactions.append(
        Transaction(account.username, "WITHDRAWAL", -amount, state.now))
    return account.cash


def reserve_cash(state, username, amount):
    """US14: hold cash for a pending buy order and return what stays available."""
    account = _active_account(state, username)
    require_positive(amount, "INVALID_AMOUNT")
    if amount > account.available_cash:
        raise TradingError("INSUFFICIENT_FUNDS")
    account.reserved_cash += amount
    return account.available_cash


def release_cash(state, username, amount):
    """US15: free previously reserved cash and return what is now available."""
    account = find_account(state, username)
    require_positive(amount, "INVALID_AMOUNT")
    if amount > account.reserved_cash:
        raise TradingError("RELEASE_EXCEEDS_RESERVED")
    account.reserved_cash -= amount
    return account.available_cash


def change_password(state, username, old_password, new_password):
    """US37: replace the password after checking the existing one."""
    account = authenticate_user(state, username, old_password)
    if not _is_strong(new_password):
        raise TradingError("WEAK_PASSWORD")
    if new_password == old_password:
        raise TradingError("PASSWORD_UNCHANGED")
    account.salt = secrets.token_hex(16)
    account.password_hash = _hash_password(new_password, account.salt)
    return account


def close_account(state, username, password):
    """US38: deactivate an account that owns nothing and has no pending orders."""
    account = authenticate_user(state, username, password)
    name = account.username
    if any(o.username == name and o.status == PENDING for o in state.orders.values()):
        raise TradingError("HAS_PENDING_ORDERS")
    if any(p.quantity > 0 for p in state.positions.get(name, {}).values()):
        raise TradingError("HAS_SHARES")
    if account.cash > 0 or account.reserved_cash > 0:
        raise TradingError("HAS_FUNDS")
    account.active = False
    state.watchlists.pop(name, None)
    state.alerts.pop(name, None)
    return account


def reconcile_cash(state, username):
    """US39: make reserved cash agree with the pending buy orders."""
    account = find_account(state, username)
    expected = sum(o.reserved_cash for o in state.orders.values()
                   if o.username == account.username and o.status == PENDING)
    if expected > account.cash:
        raise TradingError("INCONSISTENT_STATE")
    difference = expected - account.reserved_cash
    account.reserved_cash = expected
    return difference
