"""Sai Ram Devarasetty: decision tables (black box).

The comment above each table names its conditions in order. Each row is one rule:
Y condition true, N false, - irrelevant.
"""
from Srd269051821.test.subjects import SUBJECTS
from testing_support.cases import table_tests

NO = False
TABLES = {
    # is text | 1-5 letters | listed
    "US04": [("YYY", ("ACME",), ("listed", "ACME")), ("YYN", ("NOPE",), "UNKNOWN_SYMBOL"),
             ("YN-", ("12",), "INVALID_SYMBOL"), ("N--", (7,), "INVALID_SYMBOL")],
    # symbol ok | price ok | status boolean | time non-negative | not in the future
    "US05": [("YYYYY", ("ACME", 5, True, 5), "VALID"),
             ("YYYYN", ("ACME", 5, True, 999), "FUTURE_QUOTE"),
             ("YYYN-", ("ACME", 5, True, -1), "INVALID_TIMESTAMP"),
             ("YYN--", ("ACME", 5, 1, 5), "INVALID_STATUS"),
             ("YN---", ("ACME", 0, True, 5), "INVALID_PRICE"),
             ("N----", ("1", 5, True, 5), "INVALID_SYMBOL")],
    # listed | active | fresh
    "US06": [("YYY", ("ACME", 1), 1000), ("YYN", ("ACME", 99), "STALE_QUOTE"),
             ("YN-", ("IDLE", 1), "INACTIVE_STOCK"), ("N--", ("ZZZZ", 1), "UNKNOWN_SYMBOL")],
    # account exists | symbol listed | not yet watched | room left
    "US16": [("YYYY", ("present", "bolt", "has ACME"), ("ACME", "BOLT")),
             ("YYYN", ("present", "bolt", "full"), "WATCHLIST_FULL"),
             ("YYN-", ("present", "ACME", "has ACME"), "DUPLICATE_SYMBOL"),
             ("YN--", ("present", "ZZZZ", "has ACME"), "UNKNOWN_SYMBOL"),
             ("N---", ("missing", "ACME", "empty"), "UNKNOWN_ACCOUNT")],
    # account exists | symbol well formed | symbol watched
    "US17": [("YYY", ("present", "bolt", "ACME and BOLT"), ("ACME",)),
             ("YYN", ("present", "ZZZZ", "ACME and BOLT"), "NOT_IN_WATCHLIST"),
             ("YN-", ("present", "A1", "ACME and BOLT"), "INVALID_SYMBOL"),
             ("N--", ("missing", "ACME", "empty"), "UNKNOWN_ACCOUNT")],
    # sort key valid | bounds non-negative | minimum <= maximum | active only | quote in range
    "US18": [("YYYY", (True, 1, True, 400, True, "price", NO), ("AAA",)),
             ("YYYN", (True, 1, True, 400, NO, "price", True), ("AAA", "BBB")),
             ("YYN-", (True, 400, True, 1, True, "price", NO), "INVALID_FILTER"),
             ("YN--", (NO, 0, True, -2, True, "price", NO), "INVALID_FILTER"),
             ("N---", (NO, 0, NO, 0, True, "age", NO), "INVALID_SORT"),
             ("below the minimum", (True, 200, NO, 0, NO, "price", NO), ("AAA",)),
             ("above the maximum", (NO, 0, True, 200, NO, "price", NO), ("BBB",))],
    # valid day | valid minute | weekday | at or after opening | before closing
    "US28": [("YYYYY", (1, 700), "OPEN"), ("YYYYN", (1, 1000), "POST_MARKET"),
             ("YYYN-", (1, 400), "PRE_MARKET"), ("YYN--", (5, 700), "WEEKEND"),
             ("YN---", (1, 1500), "INVALID_TIME"), ("N----", (8, 700), "INVALID_TIME")],
    # list of pairs | times valid | prices valid | times differ | time rises
    "US29": [("YYYYY", ("two entries", 3, 3, 4, 3), 2),
             ("YYYYN", ("two entries", 4, 3, 3, 3), "OUT_OF_ORDER"),
             ("YYYN-", ("two entries", 3, 3, 3, 3), "DUPLICATE_TIMESTAMP"),
             ("YYN--", ("two entries", 3, 3, 4, -2), "INVALID_PRICE"),
             ("YN---", ("two entries", -3, 3, 4, 3), "INVALID_TIMESTAMP"),
             ("N----", ("not a list", 0, 0, 0, 0), "INVALID_HISTORY")],
    # listed | price valid | not in the future | active | newer than quote
    "US30": [("YYYYY", ("ACME", 9, 599), (9, 2)), ("YYYYN", ("ACME", 9, 499), "OUTDATED_TICK"),
             ("YYYN-", ("IDLE", 9, 599), "INACTIVE_STOCK"),
             ("YYN--", ("ACME", 9, 699), "INVALID_TIMESTAMP"),
             ("YN---", ("ACME", -9, 599), "INVALID_PRICE"),
             ("N----", ("ZZZZ", 9, 599), "UNKNOWN_SYMBOL")],
    # baseline valid | new price valid | price fell
    "US40": [("YYY", (200, 150), -2500), ("YYN", (200, 250), 2500),
             ("YN-", (200, 0), "INVALID_PRICE"), ("N--", (0, 0), "INVALID_BASELINE")],
    # window positive | enough history | prices in window valid
    "US41": [("YYY", (2, 4, 6, 3), 4), ("YYN", (2, 4, 0, 3), "INVALID_PRICE"),
             ("YN-", (2, 4, 6, 4), "INSUFFICIENT_HISTORY"), ("N--", (2, 4, 6, 0), "INVALID_WINDOW")],
    # known condition | numbers valid | crossing type | previous available | upward
    "US42": [("YYYY", ("CROSSES_ABOVE", 10, 11, True, 9), True),
             ("YYYN", ("CROSSES_ABOVE", 10, 11, NO, 9), False),
             ("YYN-", ("ABOVE", 10, 11, NO, 9), True),
             ("YN--", ("ABOVE", 10, 0, NO, 9), "INVALID_PRICE"),
             ("N---", ("NEAR", 10, 11, NO, 9), "INVALID_ALERT"),
             ("downward level", ("BELOW", 10, 9, NO, 9), True),
             ("downward crossing", ("CROSSES_BELOW", 10, 9, True, 11), True)],
}

test_case = table_tests(SUBJECTS, TABLES)
