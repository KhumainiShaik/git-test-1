"""Sai Ram Devarasetty: category partition (black box).

Each list is one category. Plain choices are combined; an Error choice is tried
once with every other category normal. Expected results come from the spec.
"""
from Srd269051821.test.subjects import SUBJECTS
from smts.models import MAX_PRICE as MAX
from testing_support.cases import Error as E, partition_tests

CATEGORIES = {
    "US04": [["ACME", " bolt ", E("ZZZZ"), E("TOOLONG"), E("AB1"), E(""), E(None)]],
    "US05": [["ACME", E("A1")], [1, 1000, E(0), E(MAX + 1)], [True, False, E("yes")],
             [0, 600, E(-1), E(601)]],
    "US06": [["ACME", E("ZZZZ"), E("IDLE")], [0, 30, 60, 61, 200]],
    "US16": [["present", E("missing")], ["ACME", "bolt", E("ZZZZ")],
             ["empty", "has ACME", "nineteen", "full"]],
    "US17": [["present", E("missing")], ["ACME", "bolt", E("A1")],
             ["empty", "ACME only", "ACME and BOLT"]],
    "US18": [[False, True], [100, 300, E(-1)], [False, True], [100, 300], [True, False],
             ["symbol", "price", E("volume")], [False, True]],
    "US28": [[0, 4, 5, 6, E(-1), E(7)], [0, 479, 480, 989, 990, 1439, E(-1), E(1440)]],
    "US29": [["two entries", E("empty"), E("not a list"), E("bad entry")], [1, 5, E(-1)],
             [10, E(0)], [1, 5, 9], [10, E(-3)]],
    "US30": [["ACME", E("ZZZZ"), E("IDLE")], [1, 1500, E(0)], [501, 600, E(500), E(601)]],
    "US40": [[1, 100, 999, E(0), E(-5)], [1, 100, 2000, E(0)]],
    "US41": [[10, E(0)], [20, E(-1)], [30, 31], [1, 2, 3, E(0), E(4)]],
    "US42": [["ABOVE", "BELOW", "CROSSES_ABOVE", "CROSSES_BELOW", E("SIDEWAYS")],
             [100, E(0)], [50, 100, 150, E(0)], [False, True], [50, 100, 150]],
}

test_frame = partition_tests(SUBJECTS, CATEGORIES)
