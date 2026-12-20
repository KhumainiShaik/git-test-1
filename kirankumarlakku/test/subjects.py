"""Kiran Reddy Lakku subjects: holdings, valuation and reporting (12 stories)."""
import math
from fractions import Fraction

from smts import portfolio
from smts.models import Position, Quote, Transaction
from testing_support.subject import Bool, Int, Subject, attempt, choice, rejected


# US10, US11, US12 ----------------------------------------------------------
def run_validate(quantity, reserved, cost):
    result = rejected(lambda: portfolio.validate_position(
        Position("ACME", quantity, reserved, cost)))
    return result if isinstance(result, str) else "VALID"


def spec_validate(quantity, reserved, cost):
    if quantity < 0:
        return "INVALID_QUANTITY"
    if reserved < 0 or reserved > quantity:
        return "INVALID_RESERVATION"
    if cost < 0 or (quantity == 0 and cost > 0):
        return "INVALID_COST_BASIS"
    return "VALID"


def run_reserve(held, reserved, quantity):
    position = Position("ACME", held, reserved)
    return attempt(position, lambda: portfolio.reserve_shares(position, quantity))


def spec_reserve(held, reserved, quantity):
    if quantity <= 0:
        return "INVALID_QUANTITY"
    free = held - reserved
    return "INSUFFICIENT_SHARES" if quantity > free else free - quantity


def run_release(held, reserved, quantity):
    position = Position("ACME", held, reserved)
    return attempt(position, lambda: portfolio.release_shares(position, quantity))


def spec_release(held, reserved, quantity):
    if quantity <= 0:
        return "INVALID_QUANTITY"
    if quantity > reserved:
        return "RELEASE_EXCEEDS_RESERVED"
    return held - reserved + quantity


# US22, US23, US24 ----------------------------------------------------------
def run_buy_fill(held, quantity, price, fee):
    position = Position("ACME", held, 0, held * 100)
    result = attempt(position, lambda: portfolio.apply_buy_fill(
        position, quantity, price, fee))
    if isinstance(result, str):
        return result
    return position.quantity, position.cost_basis


def spec_buy_fill(held, quantity, price, fee):
    if quantity <= 0:
        return "INVALID_QUANTITY"
    if price <= 0:
        return "INVALID_PRICE"
    if fee < 0:
        return "INVALID_FEE"
    return held + quantity, held * 100 + quantity * price + fee


def run_sell_fill(held, reserved, cost, quantity, price, fee):
    position = Position("ACME", held, reserved, cost)
    result = attempt(position, lambda: portfolio.apply_sell_fill(
        position, quantity, price, fee))
    if isinstance(result, str):
        return result
    assert position.realized_pnl == result
    return position.quantity, position.cost_basis, result


def spec_sell_fill(held, reserved, cost, quantity, price, fee):
    if quantity <= 0:
        return "INVALID_QUANTITY"
    if price <= 0:
        return "INVALID_PRICE"
    if quantity > held - reserved:
        return "INSUFFICIENT_SHARES"
    released = math.floor(Fraction(cost * quantity, held))
    return held - quantity, cost - released, quantity * price - fee - released


def run_realized(quantity, price, fee, cost):
    return rejected(lambda: portfolio.calculate_realized_pnl(quantity, price, fee, cost))


def spec_realized(quantity, price, fee, cost):
    if quantity <= 0:
        return "INVALID_QUANTITY"
    if price <= 0:
        return "INVALID_PRICE"
    if fee < 0:
        return "INVALID_FEE"
    return "INVALID_COST_BASIS" if cost < 0 else quantity * price - fee - cost


# US34, US35, US36 ----------------------------------------------------------
def run_market_value(quantity, price):
    return rejected(lambda: portfolio.calculate_market_value(quantity, price))


def spec_market_value(quantity, price):
    if quantity < 0:
        return "INVALID_QUANTITY"
    return "INVALID_PRICE" if price <= 0 else quantity * price


def run_unrealized(held, cost, price):
    return rejected(lambda: portfolio.calculate_unrealized_pnl(
        Position("ACME", held, 0, cost), price))


def spec_unrealized(held, cost, price):
    if price <= 0:
        return "INVALID_PRICE"
    return held * price - cost if held else 0


def run_total(cash, held, quoted):
    positions = {"ACME": Position("ACME", held), "GONE": Position("GONE")}
    quotes = {"ACME": Quote("ACME", 100)} if quoted == "quoted" else {}
    result = rejected(lambda: portfolio.calculate_portfolio_value(cash, positions, quotes))
    if isinstance(result, str):
        return result
    return result["holdings"], result["equity"]


def spec_total(cash, held, quoted):
    if cash < 0:
        return "INVALID_AMOUNT"
    if held < 0:
        return "INVALID_QUANTITY"
    if held == 0:
        return 0, cash
    return "MISSING_QUOTE" if quoted != "quoted" else (held * 100, cash + held * 100)


# US46, US47 ----------------------------------------------------------------
def run_return(start, end, flow):
    return rejected(lambda: portfolio.calculate_return(start, end, flow))


def spec_return(start, end, flow):
    if start < 0 or end < 0 or not isinstance(flow, int):
        return "INVALID_AMOUNT"
    base = start + (flow if flow > 0 else 0)
    if base == 0:
        return "UNDEFINED_RETURN"
    return math.trunc(Fraction((end - start - flow) * 10_000, base))


def run_allocation(cash, first, second):
    result = rejected(lambda: portfolio.calculate_asset_allocation(
        cash, {"ACME": first, "BOLT": second}))
    return result if isinstance(result, str) else tuple(sorted(result.items()))


def spec_allocation(cash, first, second):
    if min(cash, first, second) < 0:
        return "INVALID_AMOUNT"
    total = cash + first + second
    if total == 0:
        return ()
    rows = [(name, math.floor(Fraction(value * 10_000, total)))
            for name, value in (("ACME", first), ("BOLT", second)) if value > 0]
    return tuple(rows + [("CASH", math.floor(Fraction(cash * 10_000, total)))])


# US48 ----------------------------------------------------------------------
LEDGER = (
    Transaction("alice", "DEPOSIT", 100_000, 10),
    Transaction("alice", "BUY", -10_100, 20, "ACME", 10, 1000, 100),
    Transaction("bob", "DEPOSIT", 5, 20),
)


def run_report(kind, symbol, use_start, start, use_end, end):
    result = rejected(lambda: portfolio.generate_transaction_report(
        list(LEDGER), "alice", kind, symbol, start if use_start else None,
        end if use_end else None))
    if isinstance(result, str):
        return result
    return result["count"], result["net_cash"], result["total_fees"]


def spec_report(kind, symbol, use_start, start, use_end, end):
    if kind == "GIFT" or (use_start and use_end and start > end):
        return "INVALID_FILTER"
    rows = [(amount, fee) for row_kind, name, time, amount, fee in
            (("DEPOSIT", "", 10, 100_000, 0), ("BUY", "ACME", 20, -10_100, 100))
            if kind in (None, row_kind) and symbol in (None, name)
            and (not use_start or time >= start) and (not use_end or time <= end)]
    return len(rows), sum(r[0] for r in rows), sum(r[1] for r in rows)


def _reserved_within_held(v):
    return [v["reserved"] <= v["held"]]


_HOLD = {"held": Int(0, 100), "reserved": Int(0, 100), "quantity": Int(-3, 120)}

SUBJECTS = {
    "US10": Subject(
        "US10", portfolio.validate_position,
        {"quantity": Int(-3, 100), "reserved": Int(-3, 100), "cost": Int(-3, 10_000)},
        run_validate, spec_validate,
        ("VALID", "INVALID_QUANTITY", "INVALID_RESERVATION", "INVALID_COST_BASIS")),
    "US11": Subject(
        "US11", portfolio.reserve_shares, _HOLD, run_reserve, spec_reserve,
        ("OK", "INVALID_QUANTITY", "INSUFFICIENT_SHARES"), _reserved_within_held),
    "US12": Subject(
        "US12", portfolio.release_shares, _HOLD, run_release, spec_release,
        ("OK", "INVALID_QUANTITY", "RELEASE_EXCEEDS_RESERVED"), _reserved_within_held),
    "US22": Subject(
        "US22", portfolio.apply_buy_fill,
        {"held": Int(0, 100), "quantity": Int(-2, 100), "price": Int(-2, 1000),
         "fee": Int(-2, 500)},
        run_buy_fill, spec_buy_fill,
        ("OK", "INVALID_QUANTITY", "INVALID_PRICE", "INVALID_FEE")),
    "US23": Subject(
        "US23", portfolio.apply_sell_fill,
        {"held": Int(0, 20), "reserved": Int(0, 20), "cost": Int(0, 5_000),
         "quantity": Int(-2, 25), "price": Int(-2, 1000), "fee": Int(0, 200)},
        run_sell_fill, spec_sell_fill,
        ("OK", "INVALID_QUANTITY", "INVALID_PRICE", "INSUFFICIENT_SHARES"),
        lambda v: [v["reserved"] <= v["held"], v["cost"] <= v["held"] * 1000]),
    "US24": Subject(
        "US24", portfolio.calculate_realized_pnl,
        {"quantity": Int(-2, 100), "price": Int(-2, 1000), "fee": Int(-2, 500),
         "cost": Int(-2, 100_000)},
        run_realized, spec_realized,
        ("OK", "INVALID_QUANTITY", "INVALID_PRICE", "INVALID_FEE",
         "INVALID_COST_BASIS")),
    "US34": Subject(
        "US34", portfolio.calculate_market_value,
        {"quantity": Int(-3, 1000), "price": Int(-3, 1000)},
        run_market_value, spec_market_value,
        ("OK", "INVALID_QUANTITY", "INVALID_PRICE")),
    "US35": Subject(
        "US35", portfolio.calculate_unrealized_pnl,
        {"held": Int(0, 100), "cost": Int(0, 10_000), "price": Int(-2, 1000)},
        run_unrealized, spec_unrealized, ("OK", "INVALID_PRICE"),
        lambda v: [v["cost"] <= v["held"] * 1000]),
    "US36": Subject(
        "US36", portfolio.calculate_portfolio_value,
        {"cash": Int(-3, 10_000), "held": Int(-2, 50),
         "quoted": choice("quoted", "not quoted")},
        run_total, spec_total,
        ("OK", "INVALID_AMOUNT", "INVALID_QUANTITY", "MISSING_QUOTE")),
    "US46": Subject(
        "US46", portfolio.calculate_return,
        {"start": Int(-2, 10_000), "end": Int(-2, 20_000),
         "flow": Int(-10_000, 10_000)},
        run_return, spec_return, ("OK", "INVALID_AMOUNT", "UNDEFINED_RETURN")),
    "US47": Subject(
        "US47", portfolio.calculate_asset_allocation,
        {"cash": Int(-2, 1000), "first": Int(-2, 1000), "second": Int(-2, 1000)},
        run_allocation, spec_allocation, ("OK", "INVALID_AMOUNT")),
    "US48": Subject(
        "US48", portfolio.generate_transaction_report,
        {"kind": choice(None, "BUY", "DEPOSIT", "GIFT"),
         "symbol": choice(None, "ACME", "BOLT"), "use_start": Bool,
         "start": Int(0, 40), "use_end": Bool, "end": Int(0, 40)},
        run_report, spec_report, ("OK", "INVALID_FILTER")),
}
