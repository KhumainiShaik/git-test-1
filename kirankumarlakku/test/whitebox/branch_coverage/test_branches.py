"""Kiran Reddy Lakku: branch coverage (white box). T and F label the decision outcomes."""
from kirankumarlakku.test.subjects import SUBJECTS
from testing_support.cases import table_tests

NO = False
TABLES = {
    "US10": [("reservation T", (2, 3, 0), "INVALID_RESERVATION"), ("empty-cost T", (0, 0, 5), "INVALID_COST_BASIS"),
             ("both F", (2, 1, 5), "VALID")],
    "US11": [("short T", (5, 3, 3), "INSUFFICIENT_SHARES"), ("short F", (5, 3, 2), 0)],
    "US12": [("exceeds T", (5, 3, 4), "RELEASE_EXCEEDS_RESERVED"), ("exceeds F", (5, 3, 3), 5)],
    "US22": [("guards F", (1, 1, 10, 0), (2, 110)), ("fee guard T", (1, 1, 10, -5), "INVALID_FEE")],
    "US23": [("short T", (2, 2, 20, 1, 9, 0), "INSUFFICIENT_SHARES"), ("short F", (2, 0, 20, 1, 9, 0), (1, 10, -1))],
    "US24": [("guards F", (3, 3, 3, 3), 3), ("cost guard T", (3, 3, 3, -3), "INVALID_COST_BASIS")],
    "US34": [("guards F", (3, 4), 12), ("price guard T", (3, -4), "INVALID_PRICE")],
    "US35": [("empty T", (0, 0, 9), 0), ("empty F", (3, 30, 9), -3)],
    "US36": [("skip T", (7, 0, "quoted"), (0, 7)), ("missing T", (7, 1, "not quoted"), "MISSING_QUOTE"),
             ("both F", (7, 1, "quoted"), (100, 107))],
    "US46": [("flow type T", (1, 1, 1.5), "INVALID_AMOUNT"), ("zero base T", (0, 9, 0), "UNDEFINED_RETURN"),
             ("negative gain T", (9, 6, 0), -3333), ("negative gain F", (9, 9, 0), 0)],
    "US47": [("empty T", (0, 0, 0), ()), ("empty F", (2, 0, 2), (("BOLT", 5000), ("CASH", 5000)))],
    "US48": [("type guard T", ("?", None, NO, 0, NO, 0), "INVALID_FILTER"),
             ("range guard T", (None, None, True, 9, True, 1), "INVALID_FILTER"),
             ("guards F", ("BUY", "ACME", True, 1, True, 40), (1, -10_100, 100))],
}

test_case = table_tests(SUBJECTS, TABLES)
