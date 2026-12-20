"""Sai Ram Devarasetty: branch coverage (white box). T and F label the decision outcomes."""
from Srd269051821.test.subjects import SUBJECTS
from testing_support.cases import table_tests

NO = False
TABLES = {
    "US04": [("type T", (5,), "INVALID_SYMBOL"), ("pattern T", ("A B",), "INVALID_SYMBOL"),
             ("unlisted T", ("QQ",), "UNKNOWN_SYMBOL"), ("unlisted F", ("BOLT",), ("listed", "BOLT"))],
    "US05": [("status T", ("ACME", 2, None, 2), "INVALID_STATUS"),
             ("time guard T", ("ACME", 2, True, -2), "INVALID_TIMESTAMP"),
             ("future T", ("ACME", 2, True, 900), "FUTURE_QUOTE"),
             ("all F", ("ACME", 2, False, 2), "VALID")],
    "US06": [("active T", ("IDLE", 5), "INACTIVE_STOCK"), ("stale T", ("ACME", 90), "STALE_QUOTE"),
             ("both F", ("ACME", 5), 1000)],
    "US16": [("duplicate T", ("present", "ACME", "has ACME"), "DUPLICATE_SYMBOL"),
             ("limit T", ("present", "BOLT", "full"), "WATCHLIST_FULL"),
             ("both F", ("present", "BOLT", "empty"), ("BOLT",))],
    "US17": [("missing T", ("present", "BOLT", "ACME only"), "NOT_IN_WATCHLIST"),
             ("missing F", ("present", "ACME", "ACME and BOLT"), ("BOLT",))],
    "US18": [("sort guard T", (NO, 0, NO, 0, True, "x", NO), "INVALID_SORT"),
             ("bound guard T", (NO, 0, True, -5, True, "symbol", NO), "INVALID_FILTER"),
             ("range guard T", (True, 9, True, 8, True, "symbol", NO), "INVALID_FILTER"),
             ("all guards F", (True, 1, True, 500, NO, "price", NO), ("BBB", "AAA"))],
    "US28": [("day T", (-1, 0), "INVALID_TIME"), ("minute T", (0, -1), "INVALID_TIME"),
             ("weekend T", (6, 500), "WEEKEND"), ("early T", (3, 1), "PRE_MARKET"),
             ("late T", (3, 1400), "POST_MARKET"), ("late F", (3, 500), "OPEN")],
    "US29": [("loop skipped", ("empty", 0, 0, 0, 0), 0),
             ("type T", ("not a list", 0, 0, 0, 0), "INVALID_HISTORY"),
             ("shape T", ("bad entry", 2, 2, 0, 0), "INVALID_HISTORY"),
             ("time T", ("two entries", 1, 1, -1, 1), "INVALID_TIMESTAMP"),
             ("duplicate T", ("two entries", 3, 1, 3, 1), "DUPLICATE_TIMESTAMP"),
             ("order T", ("two entries", 3, 1, 2, 1), "OUT_OF_ORDER"),
             ("all F", ("two entries", 3, 1, 9, 1), 2)],
    "US30": [("time T", ("ACME", 3, 650), "INVALID_TIMESTAMP"),
             ("inactive T", ("IDLE", 3, 560), "INACTIVE_STOCK"),
             ("outdated T", ("ACME", 3, 400), "OUTDATED_TICK"),
             ("all F", ("ACME", 3, 560), (3, 2))],
    "US40": [("fall T", (10, 9), -1000), ("fall F", (10, 10), 0)],
    "US41": [("short T", (3, 3, 3, 4), "INSUFFICIENT_HISTORY"), ("short F", (3, 3, 3, 2), 3),
             ("loop rejects", (3, 3, -1, 2), "INVALID_PRICE")],
    "US42": [("unknown T", ("", 5, 5, NO, 0), "INVALID_ALERT"),
             ("above T", ("ABOVE", 5, 6, NO, 0), True),
             ("below T", ("BELOW", 5, 6, NO, 0), False),
             ("previous missing T", ("CROSSES_BELOW", 5, 4, NO, 0), False),
             ("upward T", ("CROSSES_ABOVE", 5, 6, True, 4), True),
             ("upward F", ("CROSSES_BELOW", 5, 4, True, 6), True)],
}

test_case = table_tests(SUBJECTS, TABLES)
