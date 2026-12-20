"""Kiran Reddy Lakku: statement coverage (white box).

The smallest practical set of inputs that runs every statement of each function.
"""
from kirankumarlakku.test.subjects import SUBJECTS
from testing_support.cases import table_tests

NO = False
TABLES = {
    "US10": [("reservation", (1, 2, 0), "INVALID_RESERVATION"), ("empty cost", (0, 0, 1), "INVALID_COST_BASIS"),
             ("valid", (1, 0, 1), "VALID")],
    "US11": [("short", (1, 0, 2), "INSUFFICIENT_SHARES"), ("held", (1, 0, 1), 0)],
    "US12": [("exceeds", (1, 0, 1), "RELEASE_EXCEEDS_RESERVED"), ("freed", (1, 1, 1), 1)],
    "US22": [("filled", (0, 1, 1, 1), (1, 2))],
    "US23": [("short", (1, 0, 1, 2, 1, 0), "INSUFFICIENT_SHARES"), ("sold", (1, 0, 1, 1, 2, 0), (0, 0, 1))],
    "US24": [("computed", (1, 2, 0, 1), 1)],
    "US34": [("computed", (2, 3), 6)],
    "US35": [("empty", (0, 0, 1), 0), ("valued", (1, 1, 2), 1)],
    "US36": [("missing", (0, 1, "not quoted"), "MISSING_QUOTE"), ("totalled", (0, 1, "quoted"), (100, 100))],
    "US46": [("text", (1, 1, None), "INVALID_AMOUNT"), ("undefined", (0, 0, 0), "UNDEFINED_RETURN"),
             ("loss", (2, 1, 0), -5000), ("gain", (1, 2, 0), 10_000)],
    "US47": [("empty", (0, 0, 0), ()), ("split", (1, 1, 0), (("ACME", 5000), ("CASH", 5000)))],
    "US48": [("type", ("x", None, NO, 0, NO, 0), "INVALID_FILTER"),
             ("range", (None, None, True, 2, True, 1), "INVALID_FILTER"),
             ("report", (None, None, NO, 0, NO, 0), (2, 89_900, 100))],
}

test_case = table_tests(SUBJECTS, TABLES)
