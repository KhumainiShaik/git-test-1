"""Mokshagna Reddy Inukollu: concolic testing of all 12 functions (white box).

Each search starts from the concrete seed below, records the path condition of
that run, negates one constraint at a time and solves for the next input.
Traces: docs/concolic_testing/.
"""
from mri5student.test.subjects import SUBJECTS
from testing_support.builders import PASSWORD
from testing_support.generated import concolic_tests

SEEDS = {
    "US01": ("alice", PASSWORD), "US02": ("active", PASSWORD, "Alice"),
    "US03": ("active", 500), "US13": ("active", 5000, 1000, 100),
    "US14": ("active", 5000, 1000, 100), "US15": ("active", 1000, 100, "alice"),
    "US25": ("none",), "US26": ("saved",), "US27": ("new file",),
    "US37": ("active", PASSWORD, "NewPassw0rd"),
    "US38": (PASSWORD, 0, 0, 0, False), "US39": ("active", 5000, 100, 100, True),
}

test_concolic = concolic_tests(SUBJECTS, SEEDS)
