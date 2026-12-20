"""Mokshagna Reddy Inukollu subjects: accounts, funds and persistence (12 stories)."""
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

from smts import accounts, storage
from smts.models import MAX_DEPOSIT, Alert, Transaction
from testing_support.builders import PASSWORD, account, hold, pending, state
from testing_support.subject import Bool, Int, Subject, attempt, choice, rejected

KINDS = choice("active", "inactive", "missing")
WRONG = "Wrong999x"


def _people(kind, cash=0, reserved=0):
    if kind == "missing":
        return state()
    return state(account(cash=cash, reserved=reserved, active=kind == "active"))


def _account_gate(kind):
    """Shared expectation for operations that need an active account."""
    return {"missing": "UNKNOWN_ACCOUNT", "inactive": "ACCOUNT_INACTIVE"}.get(kind)


def _is_strong(password):
    return (8 <= len(password) <= 64 and any(c.isalpha() for c in password)
            and any(c.isdigit() for c in password))


# US01 ----------------------------------------------------------------------
def run_register(username, password):
    trading = state(account("taken"))
    result = attempt(trading, lambda: accounts.register_account(
        trading, username, password))
    return result if isinstance(result, str) else "OK"


def spec_register(username, password):
    allowed = all(c.isascii() and (c.isalnum() or c == "_") for c in username)
    if not (3 <= len(username) <= 20 and allowed):
        return "INVALID_USERNAME"
    if username.lower() == "taken":
        return "USERNAME_TAKEN"
    return "OK" if _is_strong(password) else "WEAK_PASSWORD"


# US02 ----------------------------------------------------------------------
def run_authenticate(kind, password, username="Alice"):
    trading = _people(kind)
    result = attempt(trading, lambda: accounts.authenticate_user(
        trading, username, password))
    return result if isinstance(result, str) else "OK"


def spec_authenticate(kind, password, username="Alice"):
    if username is None or kind == "missing" or password != PASSWORD:
        return "INVALID_CREDENTIALS"
    return "ACCOUNT_INACTIVE" if kind == "inactive" else "OK"


# US03 ----------------------------------------------------------------------
def run_deposit(kind, amount):
    trading = _people(kind, cash=1000)
    return attempt(trading, lambda: accounts.deposit_cash(trading, "alice", amount))


def spec_deposit(kind, amount):
    if _account_gate(kind):
        return _account_gate(kind)
    if amount <= 0:
        return "INVALID_AMOUNT"
    return "LIMIT_EXCEEDED" if amount > MAX_DEPOSIT else 1000 + amount


# US13, US14 ----------------------------------------------------------------
def run_withdraw(kind, cash, reserved, amount):
    trading = _people(kind, cash, reserved)
    return attempt(trading, lambda: accounts.withdraw_cash(trading, "alice", amount))


def run_reserve(kind, cash, reserved, amount):
    trading = _people(kind, cash, reserved)
    return attempt(trading, lambda: accounts.reserve_cash(trading, "alice", amount))


def _spend_gate(kind, cash, reserved, amount):
    if _account_gate(kind):
        return _account_gate(kind)
    if amount <= 0:
        return "INVALID_AMOUNT"
    return "INSUFFICIENT_FUNDS" if amount > cash - reserved else None


def spec_withdraw(kind, cash, reserved, amount):
    return _spend_gate(kind, cash, reserved, amount) or cash - amount


def spec_reserve(kind, cash, reserved, amount):
    failure = _spend_gate(kind, cash, reserved, amount)
    return failure if failure else cash - reserved - amount


# US15 ----------------------------------------------------------------------
def run_release(kind, reserved, amount, username="alice"):
    trading = _people(kind, 10_000, reserved)
    return attempt(trading, lambda: accounts.release_cash(trading, username, amount))


def spec_release(kind, reserved, amount, username="alice"):
    if username is None or kind == "missing":
        return "UNKNOWN_ACCOUNT"
    if amount <= 0:
        return "INVALID_AMOUNT"
    if amount > reserved:
        return "RELEASE_EXCEEDS_RESERVED"
    return 10_000 - reserved + amount


# US25 ----------------------------------------------------------------------
def full_state():
    """A state that exercises every persisted section."""
    trading = state(account(cash=100_000, reserved=10_100),
                    account("bob", cash=10_100, reserved=10_100))
    hold(trading, "alice", "ACME", 10, reserved=5, cost=9_000)
    hold(trading, "alice", "BOLT", 3, reserved=1, cost=3_000)
    pending(trading, 1, reserved=10_100)
    pending(trading, 2, side="SELL", quantity=5)
    pending(trading, 3, username="bob", reserved=10_100)
    pending(trading, 4, reserved=10_100, status="CANCELLED")
    pending(trading, 5, side="SELL", quantity=1, symbol="BOLT")
    trading.transactions.append(Transaction("alice", "DEPOSIT", 100_000, 600))
    trading.watchlists["alice"] = ["ACME"]
    trading.alerts["alice"] = [Alert("ACME", "ABOVE", 1100)]
    return trading


def _alice(data):
    return data["accounts"]["alice"]


DEFECTS = {
    "none": lambda d: None,
    "wrong format": lambda d: d.update(format="old"),
    "missing section": lambda d: d.pop("quotes"),
    "negative cash": lambda d: _alice(d).update(cash=-1),
    "negative reservation": lambda d: _alice(d).update(reserved_cash=-1),
    "reserved above cash": lambda d: _alice(d).update(cash=100),
    "cash reservation mismatch": lambda d: _alice(d).update(reserved_cash=1),
    "account key mismatch": lambda d: _alice(d).update(username="bob"),
    "unexpected field": lambda d: _alice(d).update(extra=1),
    "future quote": lambda d: d["quotes"]["ACME"].update(updated_at=601),
    "quote key mismatch": lambda d: d["quotes"]["ACME"].update(symbol="BOLT"),
    "unlisted history": lambda d: d["history"].update(ZZZ=[]),
    "unordered history": lambda d: d["history"].update(ACME=[[5, 1], [4, 1]]),
    "share reservation mismatch":
        lambda d: d["positions"]["alice"]["ACME"].update(reserved=4),
    "cost without shares": lambda d: d["positions"]["alice"]["ACME"].update(
        quantity=0, reserved=0),
    "position without account":
        lambda d: d["positions"].update(carol=d["positions"]["alice"]),
    "position key mismatch":
        lambda d: d["positions"]["alice"]["ACME"].update(symbol="BOLT"),
    "order id mismatch": lambda d: d["orders"]["1"].update(order_id=9),
    "order id not yet issued": lambda d: d.update(next_order_id=1),
    "position for unlisted stock": lambda d: d["positions"]["alice"].update(
        ZZZ={"symbol": "ZZZ", "quantity": 1, "reserved": 0, "cost_basis": 1,
             "realized_pnl": 0}),
    "order without account": lambda d: d["orders"]["1"].update(username="carol"),
    "order for unlisted stock": lambda d: d["orders"]["1"].update(symbol="ZZZ"),
    "unknown order status": lambda d: d["orders"]["1"].update(status="LOST"),
    "invalid order": lambda d: d["orders"]["1"].update(quantity=0),
    "order id not a number": lambda d: d["orders"].update(x=d["orders"]["1"]),
    "negative clock": lambda d: d.update(now=-1),
    "bad next id": lambda d: d.update(next_order_id="3"),
    "not a dictionary": None,
}


def run_validate_state(defect):
    data = json.loads(json.dumps(storage.to_dict(full_state())))
    if DEFECTS[defect] is None:
        data = []
    else:
        DEFECTS[defect](data)
    result = rejected(lambda: storage.validate_state(data))
    return result if isinstance(result, str) else "OK"


def spec_validate_state(defect):
    return "OK" if defect == "none" else "INVALID_STATE"


# US26 ----------------------------------------------------------------------
def run_load(condition):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "state.json"
        good = json.dumps(storage.to_dict(full_state()))
        if condition == "empty file":
            path.write_text("", encoding="utf-8")
        elif condition == "saved":
            path.write_text(good, encoding="utf-8")
        elif condition == "not json":
            path.write_text("{half", encoding="utf-8")
        elif condition == "not utf-8":
            path.write_bytes(b"\xff\xfe\x00")
        elif condition == "bad schema":
            path.write_text('{"format": "smts-v1"}', encoding="utf-8")
        elif condition == "is a folder":
            path.mkdir()
        result = rejected(lambda: storage.load_state(path))
        if isinstance(result, str):
            return result
        return "RESTORED" if "alice" in result.accounts else "FRESH"


LOAD_OUTCOMES = {
    "saved": "RESTORED", "absent": "FRESH", "not json": "CORRUPTED_STATE",
    "not utf-8": "CORRUPTED_STATE", "bad schema": "INVALID_STATE",
    "is a folder": "STORAGE_ERROR", "empty file": "CORRUPTED_STATE",
}


# US27 ----------------------------------------------------------------------
def run_save(condition):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "state.json"
        trading = full_state()
        keep = condition in ("overwrite", "invalid state", "disk failure")
        if keep:
            path.write_text("ORIGINAL", encoding="utf-8")
        if condition == "new folder":
            path = Path(folder) / "nested" / "state.json"
        elif condition == "parent is a file":
            (Path(folder) / "file").write_text("x", encoding="utf-8")
            path = Path(folder) / "file" / "state.json"
        elif condition == "invalid state":
            trading.accounts["alice"].reserved_cash = 1
        if condition == "disk failure":
            with patch.object(storage.os, "replace", side_effect=OSError("full")):
                result = rejected(lambda: storage.save_state(trading, path))
        else:
            result = rejected(lambda: storage.save_state(trading, path))
        assert not list(Path(folder).rglob("*.tmp")), "temporary file left behind"
        if isinstance(result, str):
            if keep:
                assert path.read_text(encoding="utf-8") == "ORIGINAL"
            return result
        assert storage.load_state(path).accounts["alice"].cash == 100_000
        return "SAVED"


SAVE_OUTCOMES = {
    "new file": "SAVED", "new folder": "SAVED", "overwrite": "SAVED",
    "invalid state": "INVALID_STATE", "disk failure": "STORAGE_ERROR",
    "parent is a file": "STORAGE_ERROR",
}


# US37 ----------------------------------------------------------------------
def run_change_password(kind, old, new):
    trading = _people(kind)
    result = attempt(trading, lambda: accounts.change_password(
        trading, "alice", old, new))
    if isinstance(result, str):
        return result
    assert accounts.authenticate_user(trading, "alice", new).username == "alice"
    return "OK"


def spec_change_password(kind, old, new):
    if kind == "missing" or old != PASSWORD:
        return "INVALID_CREDENTIALS"
    if kind == "inactive":
        return "ACCOUNT_INACTIVE"
    if not _is_strong(new):
        return "WEAK_PASSWORD"
    return "PASSWORD_UNCHANGED" if new == old else "OK"


# US38 ----------------------------------------------------------------------
def run_close(password, cash, reserved, shares, has_pending):
    trading = state(account(cash=cash, reserved=reserved))
    hold(trading, "alice", "ACME", shares)
    pending(trading, 2, status="CANCELLED")
    pending(trading, 3, username="bob")
    if has_pending:
        pending(trading)
    result = attempt(trading, lambda: accounts.close_account(
        trading, "alice", password))
    if isinstance(result, str):
        return result
    assert not trading.accounts["alice"].active
    return "OK"


def spec_close(password, cash, reserved, shares, has_pending):
    if password != PASSWORD:
        return "INVALID_CREDENTIALS"
    if has_pending:
        return "HAS_PENDING_ORDERS"
    if shares > 0:
        return "HAS_SHARES"
    return "HAS_FUNDS" if cash > 0 or reserved > 0 else "OK"


# US39 ----------------------------------------------------------------------
def run_reconcile(kind, cash, recorded, held, has_order):
    trading = _people(kind, cash, recorded)
    if has_order:
        pending(trading, 1, reserved=held)
    pending(trading, 2, reserved=999, status="CANCELLED")
    pending(trading, 3, username="bob", reserved=999)
    return attempt(trading, lambda: accounts.reconcile_cash(trading, "alice"))


def spec_reconcile(kind, cash, recorded, held, has_order):
    if kind == "missing":
        return "UNKNOWN_ACCOUNT"
    expected = held if has_order else 0
    return "INCONSISTENT_STATE" if expected > cash else expected - recorded


def _reserved_within_cash(v):
    return [v["reserved"] <= v["cash"]]


_MONEY = {"kind": KINDS, "cash": Int(0, 10_000), "reserved": Int(0, 10_000),
          "amount": Int(-5, 12_000)}

SUBJECTS = {
    "US01": Subject(
        "US01", accounts.register_account,
        {"username": choice("alice", "Bob_7", "ab", "bad name", "TAKEN"),
         "password": choice(PASSWORD, "short1", "lettersonly", "1234567890")},
        run_register, spec_register,
        ("OK", "INVALID_USERNAME", "USERNAME_TAKEN", "WEAK_PASSWORD")),
    "US02": Subject(
        "US02", accounts.authenticate_user,
        {"kind": KINDS, "password": choice(PASSWORD, WRONG, None),
         "username": choice("Alice", None)},
        run_authenticate, spec_authenticate,
        ("OK", "INVALID_CREDENTIALS", "ACCOUNT_INACTIVE")),
    "US03": Subject(
        "US03", accounts.deposit_cash,
        {"kind": KINDS, "amount": Int(-5, MAX_DEPOSIT + 5)},
        run_deposit, spec_deposit,
        ("OK", "UNKNOWN_ACCOUNT", "ACCOUNT_INACTIVE", "INVALID_AMOUNT",
         "LIMIT_EXCEEDED")),
    "US13": Subject(
        "US13", accounts.withdraw_cash, _MONEY, run_withdraw, spec_withdraw,
        ("OK", "UNKNOWN_ACCOUNT", "ACCOUNT_INACTIVE", "INVALID_AMOUNT",
         "INSUFFICIENT_FUNDS"), _reserved_within_cash),
    "US14": Subject(
        "US14", accounts.reserve_cash, _MONEY, run_reserve, spec_reserve,
        ("OK", "UNKNOWN_ACCOUNT", "ACCOUNT_INACTIVE", "INVALID_AMOUNT",
         "INSUFFICIENT_FUNDS"), _reserved_within_cash),
    "US15": Subject(
        "US15", accounts.release_cash,
        {"kind": KINDS, "reserved": Int(0, 10_000), "amount": Int(-5, 12_000),
         "username": choice("alice", "ALICE", None)},
        run_release, spec_release,
        ("OK", "UNKNOWN_ACCOUNT", "INVALID_AMOUNT", "RELEASE_EXCEEDS_RESERVED")),
    "US25": Subject(
        "US25", storage.validate_state, {"defect": choice(*DEFECTS)},
        run_validate_state, spec_validate_state, ("OK", "INVALID_STATE")),
    "US26": Subject(
        "US26", storage.load_state, {"condition": choice(*LOAD_OUTCOMES)},
        run_load, LOAD_OUTCOMES.__getitem__, tuple(dict.fromkeys(LOAD_OUTCOMES.values()))),
    "US27": Subject(
        "US27", storage.save_state, {"condition": choice(*SAVE_OUTCOMES)},
        run_save, SAVE_OUTCOMES.__getitem__, tuple(dict.fromkeys(SAVE_OUTCOMES.values()))),
    "US37": Subject(
        "US37", accounts.change_password,
        {"kind": KINDS, "old": choice(PASSWORD, WRONG),
         "new": choice("NewPassw0rd", "weak", PASSWORD)},
        run_change_password, spec_change_password,
        ("OK", "INVALID_CREDENTIALS", "ACCOUNT_INACTIVE", "WEAK_PASSWORD",
         "PASSWORD_UNCHANGED")),
    "US38": Subject(
        "US38", accounts.close_account,
        {"password": choice(PASSWORD, WRONG), "cash": Int(0, 5_000),
         "reserved": Int(0, 5_000), "shares": Int(0, 50), "has_pending": Bool},
        run_close, spec_close,
        ("OK", "INVALID_CREDENTIALS", "HAS_PENDING_ORDERS", "HAS_SHARES",
         "HAS_FUNDS"), _reserved_within_cash),
    "US39": Subject(
        "US39", accounts.reconcile_cash,
        {"kind": choice("active", "missing"), "cash": Int(0, 10_000),
         "recorded": Int(0, 10_000), "held": Int(0, 12_000), "has_order": Bool},
        run_reconcile, spec_reconcile,
        ("OK", "UNKNOWN_ACCOUNT", "INCONSISTENT_STATE"),
        lambda v: [v["recorded"] <= v["cash"]]),
}
