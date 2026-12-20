"""Sai Ram Devarasetty: concolic testing of all 12 functions (white box).

Each search starts from the concrete seed below, records the path condition of
that run, negates one constraint at a time and solves for the next input.
Traces: docs/concolic_testing/.
"""
from Srd269051821.test.subjects import SUBJECTS
from testing_support.generated import concolic_tests

SEEDS = {
    "US04": ("ACME",), "US05": ("ACME", 1000, True, 600), "US06": ("ACME", 0),
    "US16": ("present", "ACME", "empty"), "US17": ("present", "ACME", "ACME only"),
    "US18": (False, 0, False, 0, True, "symbol", False),
    "US28": (0, 600), "US29": ("two entries", 1, 10, 2, 10),
    "US30": ("ACME", 1100, 550), "US40": (100, 110), "US41": (10, 20, 30, 2),
    "US42": ("ABOVE", 100, 110, False, 90),
}

test_concolic = concolic_tests(SUBJECTS, SEEDS)
