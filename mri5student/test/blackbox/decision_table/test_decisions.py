"""Mokshagna Reddy Inukollu: decision tables (black box).

The comment above each table names its conditions in order. Each row is one rule:
Y condition true, N false, - irrelevant.
"""
from mri5student.test.subjects import SUBJECTS, WRONG as W
from testing_support.builders import PASSWORD as P
from testing_support.cases import table_tests

TABLES = {
    # username well formed | username free | password strong
    "US01": [("YYY", ("alice", P), "OK"), ("YYN", ("alice", "short1"), "WEAK_PASSWORD"),
             ("YN-", ("TAKEN", P), "USERNAME_TAKEN"), ("N--", ("ab", P), "INVALID_USERNAME")],
    # account exists | password matches | account active
    "US02": [("YYY", ("active", P), "OK"), ("YYN", ("inactive", P), "ACCOUNT_INACTIVE"),
             ("YN-", ("active", W), "INVALID_CREDENTIALS"),
             ("N--", ("missing", P), "INVALID_CREDENTIALS")],
    # account exists | active | amount positive | within deposit limit
    "US03": [("YYYY", ("active", 100), 1100), ("YYYN", ("active", 100_000_001), "LIMIT_EXCEEDED"),
             ("YYN-", ("active", -1), "INVALID_AMOUNT"),
             ("YN--", ("inactive", 100), "ACCOUNT_INACTIVE"),
             ("N---", ("missing", 100), "UNKNOWN_ACCOUNT")],
    # account exists | active | amount positive | covered by available cash
    "US13": [("YYYY", ("active", 900, 100, 800), 100),
             ("YYYN", ("active", 900, 100, 801), "INSUFFICIENT_FUNDS"),
             ("YYN-", ("active", 900, 100, -1), "INVALID_AMOUNT"),
             ("YN--", ("inactive", 900, 0, 1), "ACCOUNT_INACTIVE"),
             ("N---", ("missing", 0, 0, 1), "UNKNOWN_ACCOUNT")],
    # account exists | active | amount positive | covered by available cash
    "US14": [("YYYY", ("active", 900, 100, 800), 0),
             ("YYYN", ("active", 900, 100, 801), "INSUFFICIENT_FUNDS"),
             ("YYN-", ("active", 900, 100, 0), "INVALID_AMOUNT"),
             ("YN--", ("inactive", 900, 0, 1), "ACCOUNT_INACTIVE"),
             ("N---", ("missing", 0, 0, 1), "UNKNOWN_ACCOUNT")],
    # account exists | amount positive | covered by the reservation
    "US15": [("YYY", ("active", 500, 500), 10_000),
             ("YYN", ("active", 500, 501), "RELEASE_EXCEEDS_RESERVED"),
             ("YN-", ("active", 500, -5), "INVALID_AMOUNT"),
             ("N--", ("missing", 0, 5), "UNKNOWN_ACCOUNT")],
    # format correct | sections present | records valid | totals consistent
    "US25": [("YYYY", ("none",), "OK"), ("YYYN", ("share reservation mismatch",), "INVALID_STATE"),
             ("YYN-", ("invalid order",), "INVALID_STATE"),
             ("YN--", ("missing section",), "INVALID_STATE"),
             ("N---", ("not a dictionary",), "INVALID_STATE")],
    # file exists | readable | valid JSON | valid state
    "US26": [("YYYY", ("saved",), "RESTORED"), ("YYYN", ("bad schema",), "INVALID_STATE"),
             ("YYN-", ("not json",), "CORRUPTED_STATE"),
             ("YN--", ("is a folder",), "STORAGE_ERROR"), ("N---", ("absent",), "FRESH")],
    # state valid | folder usable | replace succeeds
    "US27": [("YYY", ("new file",), "SAVED"), ("YYN", ("disk failure",), "STORAGE_ERROR"),
             ("YN-", ("parent is a file",), "STORAGE_ERROR"),
             ("N--", ("invalid state",), "INVALID_STATE")],
    # credentials valid | account active | new password strong | new differs
    "US37": [("YYYY", ("active", P, "NewPassw0rd"), "OK"),
             ("YYYN", ("active", P, P), "PASSWORD_UNCHANGED"),
             ("YYN-", ("active", P, "weak"), "WEAK_PASSWORD"),
             ("YN--", ("inactive", P, "NewPassw0rd"), "ACCOUNT_INACTIVE"),
             ("N---", ("active", W, "NewPassw0rd"), "INVALID_CREDENTIALS")],
    # password correct | no pending order | no shares | no cash
    "US38": [("YYYY", (P, 0, 0, 0, False), "OK"), ("YYYN", (P, 5, 0, 0, False), "HAS_FUNDS"),
             ("YYN-", (P, 5, 0, 1, False), "HAS_SHARES"),
             ("YN--", (P, 5, 0, 1, True), "HAS_PENDING_ORDERS"),
             ("N---", (W, 5, 0, 1, True), "INVALID_CREDENTIALS")],
    # account exists | holds fit in cash | record already matches
    "US39": [("YYY", ("active", 900, 300, 300, True), 0),
             ("YYN", ("active", 900, 0, 300, True), 300),
             ("YN-", ("active", 100, 0, 300, True), "INCONSISTENT_STATE"),
             ("N--", ("missing", 0, 0, 0, False), "UNKNOWN_ACCOUNT")],
}

test_case = table_tests(SUBJECTS, TABLES)
