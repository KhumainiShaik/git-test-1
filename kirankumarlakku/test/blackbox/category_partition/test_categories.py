"""Kiran Reddy Lakku: category partition (black box).

Each list is one category. Plain choices are combined; an Error choice is tried
once with every other category normal. Expected results come from the spec.
"""
from kirankumarlakku.test.subjects import SUBJECTS
from testing_support.cases import Error as E, partition_tests

CATEGORIES = {
    "US10": [[0, 1, 10, E(-1)], [0, 1, E(-1), E(11)], [0, 500, E(-1)]],
    "US11": [[10, 100], [0, 5, 10], [1, 5, 90, E(0), E(101)]],
    "US12": [[10, 100], [0, 5, 10], [1, 5, 10, E(0), E(101)]],
    "US22": [[0, 1, 50], [1, 10, E(0)], [1, 500, E(0)], [0, 100, E(-1)]],
    "US23": [[10, 20], [0, 5], [0, 1000, 5000], [1, 5, 10, E(0), E(21)], [1, 100, E(0)], [0, 100]],
    "US24": [[1, 10, E(0)], [1, 1000, E(0)], [0, 100, E(-1)], [0, 1000, E(-1)]],
    "US34": [[0, 1, 1000, E(-1)], [1, 1000, E(0), E(-1)]],
    "US35": [[1, 10, 100, E(0)], [0, 500, 1000], [1, 1000, E(0)]],
    "US36": [[0, 500, E(-1)], [0, 1, 50, E(-1)], ["quoted", "not quoted"]],
    "US46": [[0, 1000, E(-1)], [0, 1000, 2000, E(-1)], [-500, 0, 500]],
    "US47": [[0, 100, E(-1)], [0, 100, 900, E(-1)], [0, 100, E(-1)]],
    "US48": [[None, "BUY", "DEPOSIT", E("GIFT")], [None, "ACME", "BOLT"], [False, True], [10, 20],
             [False, True], [10, 30]],
}

test_frame = partition_tests(SUBJECTS, CATEGORIES)
