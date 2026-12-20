"""Bhanu Sai Salveru: category partition (black box).

Each list is one category. Plain choices are combined; an Error choice is tried
once with every other category normal. Expected results come from the spec.
"""
from bss22student.test.subjects import SUBJECTS
from smts.models import MAX_QUANTITY
from testing_support.cases import Error as E, partition_tests

_SIDES = ["BUY", "SELL"]
CATEGORIES = {
    "US07": [["BUY", "SELL", E("HOLD")], ["MARKET", "LIMIT", E("STOP")],
             [1, 100, E(0), E(MAX_QUANTITY + 1)], [False, True], [1000, E(0)]],
    "US08": [[1, 10, 500, E(0)], [1, 99, 1000, E(0)], ["BUY", "SELL", E("HOLD")]],
    "US09": [["active", E("inactive"), E("missing")], ["ACME", E("ZZZZ"), E("IDLE")], _SIDES,
             [1, 5, E(0)], [0, 5_100, 50_000], [0, 5, 50], [True, E(False)]],
    "US19": [_SIDES, [1, 5, E(0)], [0, 5_100, 60_000], [0, 5, 60]],
    "US20": [_SIDES, [1, 5, E(0)], [900, 1000, E(0)], [0, 4_600, 80_000], [0, 5, 60],
             [None, "later", E("past"), E("text")]],
    "US21": [["PENDING", E("EXECUTED"), E("missing")], ["LIMIT", "MARKET"], _SIDES,
             [900, 1000, 1100, E(0)], [0, 20_000]],
    "US31": [["LIMIT", E("MARKET")], ["PENDING", E("CANCELLED")], _SIDES, [500, 1000],
             [1, 500, 1000, E(0)]],
    "US32": [["own", E("other user"), E("missing"), E("executed")], _SIDES],
    "US33": [_SIDES, [900, 1000, 1100], [900, 1000, 1100], [True, False], [False, True],
             [False, True]],
    "US43": [["PENDING", E("CANCELLED"), E("missing")], _SIDES, [True, False], [0, 100],
             [0, 99, 100, 200]],
    "US44": [["own", E("other user"), E("missing")], _SIDES, [True, False], [5, 10, 50, E(0)],
             [True, False], [900, 1000, 1200, E(0)], [0, 50_000]],
    "US45": [[None, "PENDING", "CANCELLED", E("LOST")], [None, "LIMIT", "MARKET", E("STOP")],
             [False, True], [0, 10, 30], [False, True], [10, 30, 40]],
}

test_frame = partition_tests(SUBJECTS, CATEGORIES)
