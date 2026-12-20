"""Bhanu Sai Salveru: condition coverage (white box).

Rows are chosen so each atomic condition evaluates both true and false.
"""
from bss22student.test.subjects import SUBJECTS
from testing_support.cases import table_tests

NO = False
TABLES = {
    "US07": [("side unknown", (1, "MARKET", 1, NO, 0), "INVALID_SIDE"),
             ("type unknown", ("BUY", 1, 1, NO, 0), "INVALID_ORDER_TYPE"),
             ("limit supplied to market", ("BUY", "MARKET", 1, True, 0), "UNEXPECTED_LIMIT_PRICE"),
             ("limit not an int", ("BUY", "LIMIT", 1, True, "9"), "INVALID_PRICE"),
             ("all pass", ("BUY", "LIMIT", 1, True, 9), "VALID")],
    "US08": [("side unknown", (5, 5, "HOLD"), "INVALID_SIDE"),
             ("quantity not int", (None, 5, "BUY"), "INVALID_QUANTITY"),
             ("price not int", (5, None, "BUY"), "INVALID_PRICE"),
             ("side is BUY", (5, 1000, "BUY"), 5_100), ("side is not BUY", (5, 1000, "SELL"), 4_900)],
    "US09": [("account inactive", ("inactive", "ACME", "BUY", 1, 0, 0, True), "ACCOUNT_INACTIVE"),
             ("session not open", ("active", "ACME", "BUY", 1, 9_999, 0, NO), "MARKET_CLOSED"),
             ("total above cash", ("active", "ACME", "BUY", 1, 0, 0, True), "INSUFFICIENT_FUNDS"),
             ("total within cash", ("active", "ACME", "BUY", 1, 9_999, 0, True), 1_100),
             ("shares short", ("active", "ACME", "SELL", 2, 0, 1, True), "INSUFFICIENT_SHARES"),
             ("shares enough", ("active", "ACME", "SELL", 1, 0, 1, True), 900)],
    "US19": [("success", ("SELL", 1, 0, 1), (900, 0))],
    "US20": [("expiry none", ("BUY", 1, 800, 900, 0, None), (900, 0)),
             ("expiry not int", ("BUY", 1, 800, 900, 0, "text"), "INVALID_EXPIRY"),
             ("expiry not in the future", ("BUY", 1, 800, 900, 0, "past"), "INVALID_EXPIRY"),
             ("expiry in the future", ("BUY", 1, 800, 900, 0, "later"), (900, 0))],
    "US21": [("order finished", ("EXECUTED", "LIMIT", "BUY", 900, 0), "ORDER_NOT_PENDING"),
             ("funds short", ("PENDING", "MARKET", "BUY", 900, 0), "INSUFFICIENT_FUNDS"),
             ("limit and unmet", ("PENDING", "LIMIT", "BUY", 1500, 0), "PRICE_NOT_MET"),
             ("limit and met", ("PENDING", "LIMIT", "SELL", 1500, 0), (14_900, 0)),
             ("not a limit order", ("PENDING", "MARKET", "SELL", 1500, 0), (14_900, 0))],
    "US31": [("not limit", ("x", "PENDING", "BUY", 1, 1), "NOT_LIMIT_ORDER"),
             ("not pending", ("LIMIT", "x", "BUY", 1, 1), "ORDER_NOT_PENDING"),
             ("buy side", ("LIMIT", "PENDING", "BUY", 5, 5), True),
             ("sell side", ("LIMIT", "PENDING", "SELL", 5, 4), NO)],
    "US32": [("absent order", ("missing", "BUY"), "UNKNOWN_ORDER"),
             ("present, other owner", ("other user", "BUY"), "NOT_ORDER_OWNER"),
             ("present, own", ("own", "BUY"), (0, 0))],
    "US33": [("has expiry and due", ("BUY", 900, 900, True, True, NO), "EXPIRED"),
             ("has expiry, not due, plus one without", ("BUY", 900, 900, True, NO, NO), "EXECUTED"),
             ("session not open", ("BUY", 900, 900, NO, NO, NO), "PENDING"),
             ("limit unmet", ("BUY", 900, 901, True, NO, NO), "PENDING")],
    "US43": [("expiry missing", ("PENDING", "BUY", NO, 1, 1), "NOT_EXPIRED"),
             ("before expiry", ("PENDING", "BUY", True, 2, 1), "NOT_EXPIRED"),
             ("after expiry", ("PENDING", "BUY", True, 1, 2), (0, 0))],
    "US44": [("quantity omitted", ("own", "SELL", False, 0, True, 999, 0), (10, 999, 0, 10)),
             ("quantity differs", ("own", "SELL", True, 3, NO, 0, 0), (3, 1000, 0, 3)),
             ("quantity same, price same", ("own", "SELL", True, 10, True, 1000, 0), "NOTHING_TO_CHANGE"),
             ("quantity same, price differs", ("own", "SELL", True, 10, True, 999, 0), (10, 999, 0, 10))],
    "US45": [("unknown status", ("LOST", None, NO, 0, NO, 0), "INVALID_FILTER"),
             ("unknown type", (None, "STOP", NO, 0, NO, 0), "INVALID_FILTER"),
             ("filters absent", (None, None, NO, 0, NO, 0), (1, 2)),
             ("status excludes", ("CANCELLED", None, NO, 0, NO, 0), (2,)),
             ("type excludes", (None, "LIMIT", NO, 0, NO, 0), (1,)),
             ("start only", (None, None, True, 20, NO, 0), (2,)),
             ("end only", (None, None, NO, 0, True, 20), (1,)),
             ("ordered range excluding all", (None, None, True, 15, True, 25), ()),
             ("inverted range", (None, None, True, 25, True, 15), "INVALID_FILTER")],
}

test_case = table_tests(SUBJECTS, TABLES)
