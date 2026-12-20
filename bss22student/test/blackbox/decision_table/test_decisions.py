"""Bhanu Sai Salveru: decision tables (black box).

The comment above each table names its conditions in order. Each row is one rule:
Y condition true, N false, - irrelevant.
"""
from bss22student.test.subjects import SUBJECTS
from testing_support.cases import table_tests

NO = False
TABLES = {
    # side ok | type ok | quantity ok | limit price matches the type | price in range
    "US07": [("YYYY", ("BUY", "LIMIT", 2, True, 2), "VALID"),
             ("YYYN", ("BUY", "MARKET", 2, True, 2), "UNEXPECTED_LIMIT_PRICE"),
             ("YYN-", ("BUY", "LIMIT", -2, True, 2), "INVALID_QUANTITY"),
             ("YN--", ("BUY", "OTHER", 2, True, 2), "INVALID_ORDER_TYPE"),
             ("N---", ("OTHER", "LIMIT", 2, True, 2), "INVALID_SIDE"),
             ("price out of range", ("BUY", "LIMIT", 2, True, 0), "INVALID_PRICE")],
    # quantity ok | price ok | side ok | side is BUY
    "US08": [("YYYY", (2, 1000, "BUY"), 2_100), ("YYYN", (2, 1000, "SELL"), 1_900),
             ("YYN-", (2, 1000, "x"), "INVALID_SIDE"), ("YN--", (2, 0, "BUY"), "INVALID_PRICE"),
             ("N---", (0, 0, "x"), "INVALID_QUANTITY")],
    # quantity ok | account known and active | symbol listed | market open | stock active | assets
    "US09": [("YYYYY", ("active", "ACME", "BUY", 1, 1_100, 0, True), 1_100),
             ("YYYYN", ("active", "ACME", "BUY", 1, 1_099, 0, True), "INSUFFICIENT_FUNDS"),
             ("YYYN-", ("active", "IDLE", "BUY", 1, 1_100, 0, True), "INACTIVE_STOCK"),
             ("YYN--", ("active", "ACME", "BUY", 1, 1_100, 0, NO), "MARKET_CLOSED"),
             ("YN---", ("active", "ZZZZ", "BUY", 1, 1_100, 0, True), "UNKNOWN_SYMBOL"),
             ("N----", ("inactive", "ACME", "BUY", 1, 1_100, 0, True), "ACCOUNT_INACTIVE"),
             ("quantity not ok", ("active", "ACME", "BUY", -1, 1_100, 0, True), "INVALID_QUANTITY"),
             ("no account", ("missing", "ACME", "BUY", 1, 1_100, 0, True), "UNKNOWN_ACCOUNT"),
             ("selling without shares", ("active", "ACME", "SELL", 1, 0, 0, True), "INSUFFICIENT_SHARES")],
    # quantity valid | buying | assets sufficient
    "US19": [("YYY", ("BUY", 1, 1_100, 0), (0, 1)), ("YYN", ("BUY", 1, 0, 9), "INSUFFICIENT_FUNDS"),
             ("YNY", ("SELL", 1, 0, 1), (900, 0)), ("YNN", ("SELL", 1, 9_999, 0), "INSUFFICIENT_SHARES"),
             ("N--", ("BUY", 0, 0, 0), "INVALID_QUANTITY")],
    # inputs valid | buying | assets sufficient | expiry acceptable
    "US20": [("YYY", ("BUY", 1, 500, 600, 0, "later"), (600, 0)),
             ("YYN", ("BUY", 1, 500, 600, 0, "past"), "INVALID_EXPIRY"),
             ("YN-", ("BUY", 1, 500, 599, 0, "later"), "INSUFFICIENT_FUNDS"),
             ("N--", ("BUY", 1, -1, 600, 0, "later"), "INVALID_PRICE"),
             ("quantity not ok", ("BUY", 0, 500, 600, 0, "later"), "INVALID_QUANTITY"),
             ("selling without shares", ("SELL", 1, 500, 0, 0, "later"), "INSUFFICIENT_SHARES")],
    # order exists | pending | price valid | limit met | funds sufficient
    "US21": [("YYYYY", ("PENDING", "MARKET", "BUY", 1000, 10_100), (0, 10)),
             ("YYYYN", ("PENDING", "MARKET", "BUY", 1000, 10_099), "INSUFFICIENT_FUNDS"),
             ("YYYN-", ("PENDING", "LIMIT", "SELL", 1, 0), "PRICE_NOT_MET"),
             ("YYN--", ("PENDING", "LIMIT", "BUY", -1, 0), "INVALID_PRICE"),
             ("YN---", ("EXECUTED", "MARKET", "BUY", 1000, 0), "ORDER_NOT_PENDING"),
             ("N----", ("missing", "MARKET", "BUY", 1000, 0), "UNKNOWN_ORDER")],
    # limit order | pending | price valid | market at or below limit | buy side
    "US31": [("YYYYY", ("LIMIT", "PENDING", "BUY", 10, 9), True),
             ("YYYYN", ("LIMIT", "PENDING", "SELL", 10, 9), NO),
             ("YYYNY", ("LIMIT", "PENDING", "BUY", 10, 11), NO),
             ("YYYNN", ("LIMIT", "PENDING", "SELL", 10, 11), True),
             ("YYN--", ("LIMIT", "PENDING", "BUY", 10, 0), "INVALID_PRICE"),
             ("YN---", ("LIMIT", "CANCELLED", "BUY", 10, 9), "ORDER_NOT_PENDING"),
             ("N----", ("MARKET", "PENDING", "BUY", 10, 9), "NOT_LIMIT_ORDER")],
    # order exists | owned by caller | pending
    "US32": [("YYY", ("own", "BUY"), (0, 0)), ("YYN", ("executed", "BUY"), "ORDER_NOT_PENDING"),
             ("YN-", ("other user", "SELL"), "NOT_ORDER_OWNER"), ("N--", ("missing", "BUY"), "UNKNOWN_ORDER")],
    # not expired | market open | stock active | limit met
    "US33": [("YYYY", ("BUY", 800, 700, True, NO, NO), "EXECUTED"),
             ("YYYN", ("BUY", 800, 900, True, NO, NO), "PENDING"),
             ("YYN-", ("BUY", 800, 700, True, NO, True), "PENDING"),
             ("YN--", ("BUY", 800, 700, NO, NO, NO), "PENDING"),
             ("N---", ("BUY", 800, 700, NO, True, True), "EXPIRED")],
    # order exists | pending | has an expiry | expiry reached
    "US43": [("YYYY", ("PENDING", "BUY", True, 5, 6), (0, 0)),
             ("YYYN", ("PENDING", "BUY", True, 6, 5), "NOT_EXPIRED"),
             ("YYN-", ("PENDING", "BUY", NO, 5, 6), "NOT_EXPIRED"),
             ("YN--", ("CANCELLED", "BUY", True, 5, 6), "ORDER_NOT_PENDING"),
             ("N---", ("missing", "BUY", True, 5, 6), "UNKNOWN_ORDER")],
    # order exists | owner | something changes | quantity ok | price ok | assets sufficient
    "US44": [("YYYYY", ("own", "BUY", True, 1, NO, 0, 0), (1, 1000, 1_100, 0)),
             ("YYYYN", ("own", "BUY", True, 11, NO, 0, 0), "INSUFFICIENT_FUNDS"),
             ("YYYN-", ("own", "BUY", True, -1, NO, 0, 0), "INVALID_QUANTITY"),
             ("YYN--", ("own", "BUY", NO, 1, NO, 1, 0), "NOTHING_TO_CHANGE"),
             ("YN---", ("other user", "SELL", True, 1, NO, 0, 0), "NOT_ORDER_OWNER"),
             ("N----", ("missing", "SELL", True, 1, NO, 0, 0), "UNKNOWN_ORDER"),
             ("price not ok", ("own", "BUY", NO, 1, True, 0, 0), "INVALID_PRICE"),
             ("too few shares", ("own", "SELL", True, 21, NO, 0, 0), "INSUFFICIENT_SHARES")],
    # status filter valid | type filter valid | date range ordered
    "US45": [("YYY", ("CANCELLED", "MARKET", True, 0, True, 40), (2,)),
             ("YYN", ("CANCELLED", "MARKET", True, 40, True, 0), "INVALID_FILTER"),
             ("YN-", ("CANCELLED", "x", NO, 0, NO, 0), "INVALID_FILTER"),
             ("N--", ("x", "x", NO, 0, NO, 0), "INVALID_FILTER")],
}

test_case = table_tests(SUBJECTS, TABLES)
