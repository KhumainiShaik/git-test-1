"""Kiran Reddy Lakku: basis path testing (white box).

Each function has at least V(G) distinct inputs, chosen to change one decision
at a time from a baseline path. Linear independence has not been proved
formally. V(G) figures are in docs/symbolic_execution/.
"""
from kirankumarlakku.test.subjects import SUBJECTS
from testing_support.cases import table_tests

NO = False
TABLES = {
    "US10": [("baseline", (8, 3, 40), "VALID"), ("reservation type", (8, None, 40), "INVALID_RESERVATION"),
             ("reservation range", (8, 9, 40), "INVALID_RESERVATION"),
             ("empty decision", (0, 0, 0), "VALID"), ("empty-cost decision", (0, 0, 40), "INVALID_COST_BASIS")],
    "US11": [("baseline", (8, 3, 4), 1), ("availability decision", (8, 3, 6), "INSUFFICIENT_SHARES")],
    "US12": [("baseline", (8, 3, 2), 7), ("reservation decision", (8, 3, 4), "RELEASE_EXCEEDS_RESERVED")],
    "US22": [("single path", (8, 2, 50, 1), (10, 901))],
    "US23": [("baseline", (8, 0, 800, 2, 120, 4), (6, 600, 36)),
             ("availability decision", (8, 7, 800, 2, 120, 4), "INSUFFICIENT_SHARES")],
    "US24": [("single path", (8, 120, 4, 800), 156)],
    "US34": [("single path", (8, 120), 960)],
    "US35": [("baseline", (8, 800, 120), 160), ("empty decision", (0, 0, 120), 0)],
    "US36": [("baseline", (60, 4, "quoted"), (400, 460)), ("empty-position decision", (60, 0, "quoted"), (0, 60)),
             ("quote decision", (60, 4, "not quoted"), "MISSING_QUOTE"),
             ("cash decision", (-1, 4, "quoted"), "INVALID_AMOUNT")],
    "US46": [("baseline", (800, 900, 0), 1250), ("flow type decision", (800, 900, None), "INVALID_AMOUNT"),
             ("base decision", (0, 900, 0), "UNDEFINED_RETURN"), ("sign decision", (800, 700, 0), -1250)],
    "US47": [("baseline", (6, 2, 2), (("ACME", 2000), ("BOLT", 2000), ("CASH", 6000))),
             ("empty decision", (0, 0, 0), ()), ("value filter", (6, 0, 2), (("BOLT", 2500), ("CASH", 7500))),
             ("loop rejection", (6, -2, 2), "INVALID_AMOUNT"),
             ("cash decision", (-1, 0, 0), "INVALID_AMOUNT")],
    "US48": [("baseline", (None, None, NO, 0, NO, 0), (2, 89_900, 100)),
             ("type decision", ("NONE", None, NO, 0, NO, 0), "INVALID_FILTER"),
             ("range decision", (None, None, True, 8, True, 7), "INVALID_FILTER"),
             ("type term", ("WITHDRAWAL", None, NO, 0, NO, 0), (0, 0, 0)),
             ("symbol term", (None, "ACME", NO, 0, NO, 0), (1, -10_100, 100)),
             ("start term", (None, None, True, 20, NO, 0), (1, -10_100, 100)),
             ("end term", (None, None, NO, 0, True, 10), (1, 100_000, 0)),
             ("type matches deposit", ("DEPOSIT", None, NO, 0, NO, 0), (1, 100_000, 0)),
             ("type matches buy", ("BUY", None, NO, 0, NO, 0), (1, -10_100, 100)),
             ("start without end", (None, None, True, 0, NO, 0), (2, 89_900, 100)),
             ("end without start", (None, None, NO, 0, True, 40), (2, 89_900, 100)),
             ("both bounds ordered", (None, None, True, 0, True, 40), (2, 89_900, 100)),
             ("start excludes all", (None, None, True, 40, NO, 0), (0, 0, 0)),
             ("end excludes all", (None, None, NO, 0, True, 0), (0, 0, 0)),
             ("equal bounds", (None, None, True, 10, True, 10), (1, 100_000, 0)),
             ("symbol excludes all", (None, "BOLT", NO, 0, NO, 0), (0, 0, 0)),
             ("type and symbol agree", ("BUY", "ACME", NO, 0, NO, 0), (1, -10_100, 100)),
             ("type and symbol disagree", ("DEPOSIT", "ACME", NO, 0, NO, 0), (0, 0, 0)),
             ("type given, nothing matches", ("SELL", None, NO, 0, NO, 0), (0, 0, 0))],
}

test_case = table_tests(SUBJECTS, TABLES)
