"""Kiran Reddy Lakku: condition coverage (white box).

Rows are chosen so each atomic condition evaluates both true and false.
"""
from kirankumarlakku.test.subjects import SUBJECTS
from testing_support.cases import table_tests

NO = False
TABLES = {
    "US10": [("reserved not int", (2, 0.5, 0), "INVALID_RESERVATION"),
             ("reserved below zero", (2, -1, 0), "INVALID_RESERVATION"),
             ("reserved above quantity", (2, 3, 0), "INVALID_RESERVATION"),
             ("quantity zero, cost zero", (0, 0, 0), "VALID"), ("quantity zero, cost set", (0, 0, 2), "INVALID_COST_BASIS"),
             ("quantity non-zero", (2, 1, 2), "VALID")],
    "US11": [("free shares short", (2, 1, 2), "INSUFFICIENT_SHARES"), ("free shares enough", (2, 1, 1), 0)],
    "US12": [("above reservation", (2, 1, 2), "RELEASE_EXCEEDS_RESERVED"), ("within", (2, 1, 1), 2)],
    "US22": [("fee not int", (0, 1, 1, "0"), "INVALID_FEE"), ("fee negative", (0, 1, 1, -1), "INVALID_FEE"),
             ("fee accepted", (0, 1, 1, 0), (1, 1))],
    "US23": [("above free", (3, 0, 3, 4, 1, 0), "INSUFFICIENT_SHARES"), ("within free", (3, 0, 3, 3, 1, 0), (0, 0, 0))],
    "US24": [("quantity not int", (True, 1, 0, 0), "INVALID_QUANTITY"), ("fee not int", (1, 1, None, 0), "INVALID_FEE"),
             ("cost not int", (1, 1, 0, 2.5), "INVALID_COST_BASIS"), ("all pass", (1, 1, 0, 0), 1)],
    "US34": [("quantity not int", ("2", 1), "INVALID_QUANTITY"), ("price not int", (2, None), "INVALID_PRICE"),
             ("pass", (2, 1), 2)],
    "US35": [("holding empty", (0, 0, 3), 0), ("holding present", (1, 1, 3), 2)],
    "US36": [("position empty", (1, 0, "quoted"), (0, 1)), ("symbol unquoted", (1, 2, "not quoted"), "MISSING_QUOTE"),
             ("symbol quoted", (1, 2, "quoted"), (200, 201))],
    "US46": [("flow not int", (1, 1, "0"), "INVALID_AMOUNT"), ("base zero", (0, 0, -1), "UNDEFINED_RETURN"),
             ("gain below zero", (5, 4, 0), -2000), ("gain not below zero", (5, 5, 0), 0)],
    "US47": [("total zero", (0, 0, 0), ()), ("value positive and zero", (0, 0, 5), (("BOLT", 10_000), ("CASH", 0)))],
    "US48": [("unknown kind", ("GIFT", None, NO, 0, NO, 0), "INVALID_FILTER"),
             ("kind absent", (None, None, NO, 0, NO, 0), (2, 89_900, 100)),
             ("kind present and matching", ("DEPOSIT", None, NO, 0, NO, 0), (1, 100_000, 0)),
             ("symbol mismatch", (None, "BOLT", NO, 0, NO, 0), (0, 0, 0)),
             ("symbol match", (None, "ACME", NO, 0, NO, 0), (1, -10_100, 100)),
             ("start only", (None, None, True, 15, NO, 0), (1, -10_100, 100)),
             ("end only", (None, None, NO, 0, True, 15), (1, 100_000, 0)),
             ("ordered range", (None, None, True, 11, True, 19), (0, 0, 0)),
             ("inverted range", (None, None, True, 19, True, 11), "INVALID_FILTER")],
}

test_case = table_tests(SUBJECTS, TABLES)
