"""Sai Ram Devarasetty: basis path testing (white box).

Each function has at least V(G) distinct inputs, chosen to change one decision
at a time from a baseline path. Linear independence has not been proved
formally. V(G) figures are in docs/symbolic_execution/.
"""
from Srd269051821.test.subjects import SUBJECTS
from testing_support.cases import table_tests

NO = False
TABLES = {
    "US04": [("baseline", ("BOLT",), ("listed", "BOLT")), ("catalogue decision", ("AAAA",), "UNKNOWN_SYMBOL")],
    "US05": [("baseline", ("ACME", 7, True, 7), "VALID"),
             ("status decision", ("ACME", 7, "on", 7), "INVALID_STATUS"),
             ("type of time decision", ("ACME", 7, True, None), "INVALID_TIMESTAMP"),
             ("sign of time decision", ("ACME", 7, True, -7), "INVALID_TIMESTAMP"),
             ("future decision", ("ACME", 7, True, 607), "FUTURE_QUOTE")],
    "US06": [("baseline", ("ACME", 3), 1000), ("activity decision", ("IDLE", 3), "INACTIVE_STOCK"),
             ("age decision", ("ACME", 63), "STALE_QUOTE")],
    "US16": [("baseline", ("present", "BOLT", "empty"), ("BOLT",)),
             ("duplicate decision", ("present", "ACME", "has ACME"), "DUPLICATE_SYMBOL"),
             ("capacity decision", ("present", "ACME", "full"), "WATCHLIST_FULL")],
    "US17": [("baseline", ("present", "ACME", "ACME only"), ()),
             ("membership decision", ("present", "BOLT", "empty"), "NOT_IN_WATCHLIST"),
             ("comprehension keeps others", ("present", "BOLT", "ACME and BOLT"), ("ACME",)),
             ("account decision", ("missing", "ACME", "empty"), "UNKNOWN_ACCOUNT")],
    "US18": [("baseline", (True, 50, True, 350, True, "symbol", NO), ("AAA",)),
             ("sort decision", (True, 50, True, 350, True, "none", NO), "INVALID_SORT"),
             ("bound type decision", (True, 1.5, True, 350, True, "symbol", NO), "INVALID_FILTER"),
             ("bound sign decision", (True, -50, True, 350, True, "symbol", NO), "INVALID_FILTER"),
             ("range decision", (True, 350, True, 50, True, "symbol", NO), "INVALID_FILTER"),
             ("availability decision", (True, 50, True, 350, NO, "symbol", NO), ("AAA", "BBB")),
             ("minimum decision", (True, 150, True, 350, NO, "symbol", NO), ("AAA",)),
             ("maximum decision", (True, 50, True, 150, NO, "symbol", NO), ("BBB",)),
             ("no minimum", (NO, 0, True, 150, NO, "symbol", NO), ("BBB",)),
             ("no maximum", (True, 150, NO, 0, NO, "symbol", NO), ("AAA",)),
             ("price sort key", (NO, 0, NO, 0, True, "price", NO), ("AAA",)),
             ("descending path", (NO, 0, NO, 0, NO, "price", True), ("AAA", "BBB")),
             ("maximum sign decision", (NO, 0, True, -1, True, "symbol", NO), "INVALID_FILTER"),
             ("maximum type decision", (NO, 0, True, "9", True, "symbol", NO), "INVALID_FILTER"),
             ("minimum removes all", (True, 301, NO, 0, True, "symbol", NO), ()),
             ("maximum removes all", (NO, 0, True, 99, NO, "symbol", NO), ())],
    "US28": [("baseline", (0, 720), "OPEN"), ("day validity", (10, 720), "INVALID_TIME"),
             ("minute validity", (0, -5), "INVALID_TIME"), ("weekend decision", (5, 720), "WEEKEND"),
             ("opening decision", (0, 72), "PRE_MARKET"), ("closing decision", (0, 1072), "POST_MARKET"),
             ("day type decision", ("1", 0), "INVALID_TIME"),
             ("minute type decision", (1, "0"), "INVALID_TIME")],
    "US29": [("baseline", ("two entries", 10, 5, 20, 5), 2),
             ("container decision", ("not a list", 0, 0, 0, 0), "INVALID_HISTORY"),
             ("zero loop iterations", ("empty", 0, 0, 0, 0), 0),
             ("entry decision", ("bad entry", 10, 5, 0, 0), "INVALID_HISTORY"),
             ("time decision", ("two entries", -10, 5, 20, 5), "INVALID_TIMESTAMP"),
             ("equality decision", ("two entries", 10, 5, 10, 5), "DUPLICATE_TIMESTAMP"),
             ("order decision", ("two entries", 10, 5, 5, 5), "OUT_OF_ORDER"),
             ("entry type decision", ("scalar entry", 0, 0, 0, 0), "INVALID_HISTORY"),
             ("time type decision", ("two entries", 1.5, 5, 20, 5), "INVALID_TIMESTAMP")],
    "US30": [("baseline", ("ACME", 800, 580), (800, 2)),
             ("time decision", ("ACME", 800, 680), "INVALID_TIMESTAMP"),
             ("activity decision", ("IDLE", 800, 580), "INACTIVE_STOCK"),
             ("age decision", ("ACME", 800, 480), "OUTDATED_TICK"),
             ("time type decision", ("ACME", 800, None), "INVALID_TIMESTAMP")],
    "US40": [("baseline", (50, 60), 2000), ("sign decision", (50, 40), -2000)],
    "US41": [("baseline", (4, 5, 6, 3), 5), ("length decision", (4, 5, 6, 4), "INSUFFICIENT_HISTORY"),
             ("loop rejection", (4, 5, -6, 1), "INVALID_PRICE")],
    "US42": [("baseline above", ("ABOVE", 40, 50, NO, 0), True),
             ("condition decision", ("OVER", 40, 50, NO, 0), "INVALID_ALERT"),
             ("below decision", ("BELOW", 40, 50, NO, 0), False),
             ("previous decision", ("CROSSES_ABOVE", 40, 50, NO, 0), False),
             ("upward decision", ("CROSSES_ABOVE", 40, 50, True, 30), True),
             ("downward path", ("CROSSES_BELOW", 40, 30, True, 50), True)],
}

test_case = table_tests(SUBJECTS, TABLES)
