"""Bhanu Sai Salveru: concolic testing of all 12 functions (white box).

Each search starts from the concrete seed below, records the path condition of
that run, negates one constraint at a time and solves for the next input.
Traces: docs/concolic_testing/.
"""
from bss22student.test.subjects import SUBJECTS
from testing_support.generated import concolic_tests

SEEDS = {
    "US07": ("BUY", "MARKET", 1, False, 100), "US08": (10, 1000, "BUY"),
    "US09": ("active", "ACME", "BUY", 1, 5000, 0, True),
    "US19": ("BUY", 1, 5000, 0), "US20": ("BUY", 1, 900, 5000, 0, None),
    "US21": ("PENDING", "LIMIT", "BUY", 900, 0),
    "US31": ("LIMIT", "PENDING", "BUY", 500, 400), "US32": ("own", "BUY"),
    "US33": ("BUY", 1000, 900, True, False, False),
    "US43": ("PENDING", "BUY", True, 100, 200),
    "US44": ("own", "BUY", True, 5, False, 1000, 0),
    "US45": (None, None, False, 0, False, 0),
}

test_concolic = concolic_tests(SUBJECTS, SEEDS)
