"""Sai Ram Devarasetty: statement coverage (white box).

The smallest practical set of inputs that runs every statement of each function.
"""
from Srd269051821.test.subjects import SUBJECTS
from testing_support.cases import table_tests

NO = False
TABLES = {
    "US04": [("not text", (None,), "INVALID_SYMBOL"), ("bad format", ("1",), "INVALID_SYMBOL"),
             ("unlisted", ("ZZ",), "UNKNOWN_SYMBOL"), ("listed", ("ACME",), ("listed", "ACME"))],
    "US05": [("price", ("ACME", 0, True, 1), "INVALID_PRICE"),
             ("status", ("ACME", 1, "yes", 1), "INVALID_STATUS"),
             ("time", ("ACME", 1, True, -1), "INVALID_TIMESTAMP"),
             ("future", ("ACME", 1, True, 601), "FUTURE_QUOTE"),
             ("valid", ("ACME", 1, True, 1), "VALID")],
    "US06": [("inactive", ("IDLE", 0), "INACTIVE_STOCK"), ("stale", ("ACME", 61), "STALE_QUOTE"),
             ("returned", ("ACME", 0), 1000)],
    "US16": [("duplicate", ("present", "ACME", "has ACME"), "DUPLICATE_SYMBOL"),
             ("full", ("present", "ACME", "full"), "WATCHLIST_FULL"),
             ("added", ("present", "ACME", "empty"), ("ACME",))],
    "US17": [("absent", ("present", "ACME", "empty"), "NOT_IN_WATCHLIST"),
             ("removed", ("present", "ACME", "ACME only"), ())],
    "US18": [("sort", (NO, 0, NO, 0, True, "x", NO), "INVALID_SORT"),
             ("bound", (True, -1, NO, 0, True, "symbol", NO), "INVALID_FILTER"),
             ("range", (True, 2, True, 1, True, "symbol", NO), "INVALID_FILTER"),
             ("rows", (NO, 0, NO, 0, True, "symbol", NO), ("AAA",))],
    "US28": [("bad day", (7, 0), "INVALID_TIME"), ("bad minute", (0, 1440), "INVALID_TIME"),
             ("weekend", (5, 0), "WEEKEND"), ("early", (0, 0), "PRE_MARKET"),
             ("late", (0, 1000), "POST_MARKET"), ("open", (0, 600), "OPEN")],
    "US29": [("type", ("not a list", 0, 0, 0, 0), "INVALID_HISTORY"),
             ("entry", ("bad entry", 1, 1, 0, 0), "INVALID_HISTORY"),
             ("time", ("two entries", -1, 1, 1, 1), "INVALID_TIMESTAMP"),
             ("duplicate", ("two entries", 1, 1, 1, 1), "DUPLICATE_TIMESTAMP"),
             ("order", ("two entries", 2, 1, 1, 1), "OUT_OF_ORDER"),
             ("valid", ("two entries", 1, 1, 2, 1), 2)],
    "US30": [("future", ("ACME", 1, 601), "INVALID_TIMESTAMP"),
             ("inactive", ("IDLE", 1, 550), "INACTIVE_STOCK"),
             ("outdated", ("ACME", 1, 500), "OUTDATED_TICK"), ("applied", ("ACME", 1, 550), (1, 2))],
    "US40": [("fall", (2, 1), -5000), ("rise", (1, 2), 10_000)],
    "US41": [("short", (1, 1, 1, 4), "INSUFFICIENT_HISTORY"), ("mean", (1, 1, 1, 3), 1)],
    "US42": [("unknown", ("X", 1, 1, NO, 0), "INVALID_ALERT"), ("above", ("ABOVE", 1, 1, NO, 0), True),
             ("below", ("BELOW", 1, 1, NO, 0), True),
             ("no previous", ("CROSSES_ABOVE", 1, 1, NO, 0), False),
             ("cross up", ("CROSSES_ABOVE", 2, 2, True, 1), True),
             ("cross down", ("CROSSES_BELOW", 1, 1, True, 2), True)],
}

test_case = table_tests(SUBJECTS, TABLES)
