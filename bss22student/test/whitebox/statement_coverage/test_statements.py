"""Bhanu Sai Salveru: statement coverage (white box).

The smallest practical set of inputs that runs every statement of each function.
"""
from bss22student.test.subjects import SUBJECTS
from testing_support.cases import table_tests

NO = False
TABLES = {
    "US07": [("side", ("x", "MARKET", 1, NO, 0), "INVALID_SIDE"),
             ("type", ("BUY", "x", 1, NO, 0), "INVALID_ORDER_TYPE"),
             ("market with price", ("BUY", "MARKET", 1, True, 1), "UNEXPECTED_LIMIT_PRICE"),
             ("limit", ("BUY", "LIMIT", 1, True, 1), "VALID")],
    "US08": [("side", (1, 1, "x"), "INVALID_SIDE"), ("priced", (1, 1000, "BUY"), 1_100)],
    "US09": [("inactive", ("inactive", "ACME", "BUY", 1, 0, 0, True), "ACCOUNT_INACTIVE"),
             ("closed", ("active", "ACME", "BUY", 1, 0, 0, NO), "MARKET_CLOSED"),
             ("funds", ("active", "ACME", "BUY", 1, 0, 0, True), "INSUFFICIENT_FUNDS"),
             ("shares", ("active", "ACME", "SELL", 1, 0, 0, True), "INSUFFICIENT_SHARES"),
             ("accepted", ("active", "ACME", "BUY", 1, 2_000, 0, True), 1_100)],
    "US19": [("executes", ("BUY", 1, 2_000, 0), (900, 1))],
    "US20": [("expiry", ("BUY", 1, 1000, 2_000, 0, "past"), "INVALID_EXPIRY"),
             ("buy", ("BUY", 1, 1000, 2_000, 0, None), (1_100, 0)),
             ("sell", ("SELL", 1, 1000, 0, 1, None), (0, 1))],
    "US21": [("not met", ("PENDING", "LIMIT", "BUY", 1100, 0), "PRICE_NOT_MET"),
             ("funds", ("PENDING", "MARKET", "BUY", 1000, 0), "INSUFFICIENT_FUNDS"),
             ("buy", ("PENDING", "LIMIT", "BUY", 1000, 0), (0, 10)),
             ("sell", ("PENDING", "LIMIT", "SELL", 1000, 0), (9_900, 0))],
    "US31": [("market", ("MARKET", "PENDING", "BUY", 1, 1), "NOT_LIMIT_ORDER"),
             ("done", ("LIMIT", "CANCELLED", "BUY", 1, 1), "ORDER_NOT_PENDING"),
             ("buy", ("LIMIT", "PENDING", "BUY", 1, 1), True),
             ("sell", ("LIMIT", "PENDING", "SELL", 1, 1), True)],
    "US32": [("missing order", ("missing", "BUY"), "UNKNOWN_ORDER"),
             ("finished order", ("executed", "BUY"), "ORDER_NOT_PENDING"),
             ("cancelled", ("own", "BUY"), (0, 0)),
             ("not owner", ("other user", "BUY"), "NOT_ORDER_OWNER")],
    "US33": [("expires", ("BUY", 1000, 1000, True, True, NO), "EXPIRED"),
             ("executes", ("BUY", 1000, 1000, True, NO, NO), "EXECUTED"),
             ("closed", ("BUY", 1000, 1000, NO, NO, NO), "PENDING"),
             ("rejected quote", ("BUY", 1000, 1000, True, NO, True), "PENDING")],
    "US43": [("early", ("PENDING", "BUY", True, 2, 1), "NOT_EXPIRED"),
             ("expires", ("PENDING", "BUY", True, 1, 2), (0, 0))],
    "US44": [("nothing", ("own", "BUY", NO, 0, NO, 0, 0), "NOTHING_TO_CHANGE"),
             ("amends", ("own", "BUY", True, 1, NO, 0, 0), (1, 1000, 1_100, 0))],
    "US45": [("status", ("x", None, NO, 0, NO, 0), "INVALID_FILTER"),
             ("type", (None, "x", NO, 0, NO, 0), "INVALID_FILTER"),
             ("range", (None, None, True, 2, True, 1), "INVALID_FILTER"),
             ("rows", (None, None, NO, 0, NO, 0), (1, 2))],
}

test_case = table_tests(SUBJECTS, TABLES)
