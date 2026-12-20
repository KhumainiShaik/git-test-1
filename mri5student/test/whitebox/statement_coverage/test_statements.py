"""Mokshagna Reddy Inukollu: statement coverage (white box).

The smallest practical set of inputs that runs every statement of each function.
"""
from mri5student.test.subjects import SUBJECTS, WRONG as W
from testing_support.builders import PASSWORD as P
from testing_support.cases import table_tests

TABLES = {
    "US01": [("rejects name", ("ab", P), "INVALID_USERNAME"),
             ("rejects duplicate", ("taken", P), "USERNAME_TAKEN"),
             ("rejects password", ("alice", "short1"), "WEAK_PASSWORD"),
             ("stores account", ("alice", P), "OK")],
    "US02": [("unknown", ("missing", P), "INVALID_CREDENTIALS"),
             ("hash mismatch", ("active", W), "INVALID_CREDENTIALS"),
             ("inactive", ("inactive", P), "ACCOUNT_INACTIVE"),
             ("success", ("active", P), "OK")],
    "US03": [("unknown account", ("missing", 1), "UNKNOWN_ACCOUNT"),
             ("inactive account", ("inactive", 1), "ACCOUNT_INACTIVE"),
             ("over limit", ("active", 100_000_001), "LIMIT_EXCEEDED"),
             ("success", ("active", 1), 1001)],
    "US13": [("insufficient", ("active", 1, 0, 2), "INSUFFICIENT_FUNDS"),
             ("success", ("active", 2, 0, 1), 1)],
    "US14": [("insufficient", ("active", 1, 0, 2), "INSUFFICIENT_FUNDS"),
             ("success", ("active", 2, 0, 1), 1)],
    "US15": [("exceeds", ("active", 1, 2), "RELEASE_EXCEEDS_RESERVED"),
             ("success", ("active", 2, 1), 9999)],
    "US25": [("success", ("none",), "OK"),
             ("guard fails", ("wrong format",), "INVALID_STATE"),
             ("business rule fails", ("future quote",), "INVALID_STATE"),
             ("malformed record", ("unexpected field",), "INVALID_STATE")],
    "US26": [("fresh", ("absent",), "FRESH"), ("read fails", ("is a folder",), "STORAGE_ERROR"),
             ("decode fails", ("not json",), "CORRUPTED_STATE"),
             ("restores", ("saved",), "RESTORED")],
    "US27": [("success", ("new file",), "SAVED"),
             ("replace fails", ("disk failure",), "STORAGE_ERROR")],
    "US37": [("weak", ("active", P, "weak"), "WEAK_PASSWORD"),
             ("unchanged", ("active", P, P), "PASSWORD_UNCHANGED"),
             ("changes", ("active", P, "NewPassw0rd"), "OK")],
    "US38": [("pending", (P, 0, 0, 0, True), "HAS_PENDING_ORDERS"),
             ("shares", (P, 0, 0, 1, False), "HAS_SHARES"),
             ("funds", (P, 1, 0, 0, False), "HAS_FUNDS"),
             ("closes", (P, 0, 0, 0, False), "OK")],
    "US39": [("impossible", ("active", 0, 0, 1, True), "INCONSISTENT_STATE"),
             ("corrects", ("active", 5, 0, 1, True), 1)],
}

test_case = table_tests(SUBJECTS, TABLES)
