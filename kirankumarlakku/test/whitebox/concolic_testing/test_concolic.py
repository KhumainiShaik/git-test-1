"""Kiran Reddy Lakku: concolic testing of all 12 functions (white box).

Each search starts from the concrete seed below, records the path condition of
that run, negates one constraint at a time and solves for the next input.
Traces: docs/concolic_testing/.
"""
from kirankumarlakku.test.subjects import SUBJECTS
from testing_support.generated import concolic_tests

SEEDS = {
    "US10": (10, 0, 500), "US11": (10, 2, 3), "US12": (10, 5, 3),
    "US22": (10, 5, 100, 1), "US23": (10, 0, 1000, 5, 100, 1),
    "US24": (5, 100, 1, 200), "US34": (5, 100), "US35": (10, 500, 100),
    "US36": (100, 5, "quoted"), "US46": (1000, 1100, 0),
    "US47": (100, 100, 100), "US48": (None, None, False, 0, False, 0),
}

test_concolic = concolic_tests(SUBJECTS, SEEDS)
