"""Mokshagna Reddy Inukollu: category partition (black box).

Each list is one category. Plain choices are combined; an Error choice is tried
once with every other category normal. Expected results come from the spec.
"""
from mri5student.test.subjects import DEFECTS, LOAD_OUTCOMES, SAVE_OUTCOMES, SUBJECTS, WRONG as W
from smts.models import MAX_DEPOSIT as MAX
from testing_support.builders import PASSWORD as P
from testing_support.cases import Error as E, partition_tests

_ACCOUNT = ["active", E("inactive"), E("missing")]
CATEGORIES = {
    "US01": [["alice", "Bob_7", E("ab"), E("bad name"), E("TAKEN")],
             [P, E("short1"), E("lettersonly"), E("1234567890")]],
    "US02": [_ACCOUNT, [P, E(W), E(None)], ["Alice", E(None)]],
    "US03": [_ACCOUNT, [1, 500, MAX, E(0), E(MAX + 1)]],
    "US13": [_ACCOUNT, [5000], [0, 1000], [1, 4000, E(0), E(6000)]],
    "US14": [_ACCOUNT, [5000], [0, 1000], [1, 4000, E(0), E(6000)]],
    "US15": [_ACCOUNT, [0, 3000], [1, 3000, E(0), E(6000)], ["alice", "ALICE", E(None)]],
    "US25": [list(DEFECTS)],
    "US26": [list(LOAD_OUTCOMES)],
    "US27": [list(SAVE_OUTCOMES)],
    "US37": [_ACCOUNT, [P, E(W)], ["NewPassw0rd", E("weak"), E(P)]],
    "US38": [[P, E(W)], [0, E(100)], [0, E(100)], [0, E(3)], [False, True]],
    "US39": [["active", E("missing")], [1000, 5000], [0, 500], [0, 1000, E(9000)],
             [True, False]],
}

test_frame = partition_tests(SUBJECTS, CATEGORIES)
