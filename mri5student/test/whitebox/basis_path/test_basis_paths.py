"""Mokshagna Reddy Inukollu: basis path testing (white box).

Each function has at least V(G) distinct inputs, chosen to change one decision
at a time from a baseline path. Linear independence has not been proved
formally. V(G) figures are in docs/symbolic_execution/.
"""
from mri5student.test.subjects import SUBJECTS, WRONG as W
from testing_support.builders import PASSWORD as P
from testing_support.cases import table_tests

TABLES = {
    "US01": [("baseline", ("alice", P), "OK"),
             ("type decision", (None, P), "INVALID_USERNAME"),
             ("pattern decision", ("no!", P), "INVALID_USERNAME"),
             ("uniqueness decision", ("taken", P), "USERNAME_TAKEN"),
             ("strength decision", ("alice", "weak"), "WEAK_PASSWORD")],
    "US02": [("baseline", ("active", P), "OK"),
             ("username type decision", ("active", P, None), "INVALID_CREDENTIALS"),
             ("account decision", ("missing", P), "INVALID_CREDENTIALS"),
             ("password type decision", ("active", None), "INVALID_CREDENTIALS"),
             ("digest decision", ("active", W), "INVALID_CREDENTIALS"),
             ("active decision", ("inactive", P), "ACCOUNT_INACTIVE")],
    "US03": [("baseline", ("active", 5), 1005),
             ("limit decision", ("active", 100_000_005), "LIMIT_EXCEEDED")],
    "US13": [("baseline", ("active", 5, 0, 5), 0),
             ("funds decision", ("active", 5, 0, 6), "INSUFFICIENT_FUNDS")],
    "US14": [("baseline", ("active", 5, 0, 5), 0),
             ("funds decision", ("active", 5, 0, 6), "INSUFFICIENT_FUNDS")],
    "US15": [("baseline", ("active", 5, 5), 10_000),
             ("reservation decision", ("active", 5, 6), "RELEASE_EXCEEDS_RESERVED")],
    "US25": [("baseline", ("none",), "OK"),
             ("format decision", ("wrong format",), "INVALID_STATE"),
             ("section loop", ("missing section",), "INVALID_STATE"),
             ("domain handler", ("negative clock",), "INVALID_STATE"),
             ("malformed handler", ("unexpected field",), "INVALID_STATE")],
    "US26": [("baseline", ("saved",), "RESTORED"), ("existence decision", ("absent",), "FRESH"),
             ("OS handler", ("is a folder",), "STORAGE_ERROR"),
             ("value handler", ("not json",), "CORRUPTED_STATE")],
    "US27": [("baseline", ("new file",), "SAVED"),
             ("OS handler before temporary", ("parent is a file",), "STORAGE_ERROR"),
             ("OS handler after temporary", ("disk failure",), "STORAGE_ERROR")],
    "US37": [("baseline", ("active", P, "Fresh1234"), "OK"),
             ("strength decision", ("active", P, "short"), "WEAK_PASSWORD"),
             ("difference decision", ("active", P, P), "PASSWORD_UNCHANGED")],
    "US38": [("baseline", (P, 0, 0, 0, False), "OK"),
             ("pending decision", (P, 0, 0, 0, True), "HAS_PENDING_ORDERS"),
             ("share decision", (P, 0, 0, 9, False), "HAS_SHARES"),
             ("cash decision", (P, 9, 0, 0, False), "HAS_FUNDS"),
             ("reservation decision", (P, 0, 9, 0, False), "HAS_FUNDS"),
             ("credential failure path", (W, 0, 0, 0, False), "INVALID_CREDENTIALS"),
             ("pending checked before shares", (P, 0, 0, 3, True), "HAS_PENDING_ORDERS"),
             ("shares checked before cash", (P, 5, 0, 3, False), "HAS_SHARES")],
    "US39": [("baseline", ("active", 9, 3, 3, True), 0),
             ("no matching orders", ("active", 9, 3, 3, False), -3),
             ("consistency decision", ("active", 2, 0, 3, True), "INCONSISTENT_STATE"),
             ("account lookup decision", ("missing", 0, 0, 0, False), "UNKNOWN_ACCOUNT"),
             ("adjustment path", ("active", 9, 0, 3, True), 3)],
}

test_case = table_tests(SUBJECTS, TABLES)
