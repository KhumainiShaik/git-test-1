"""Kiran Reddy Lakku: decision tables (black box).

The comment above each table names its conditions in order. Each row is one rule:
Y condition true, N false, - irrelevant.
"""
from kirankumarlakku.test.subjects import SUBJECTS
from testing_support.cases import table_tests

NO = False
TABLES = {
    # quantity >= 0 | 0 <= reserved <= quantity | cost >= 0 | empty implies zero cost
    "US10": [("YYYY", (3, 1, 9), "VALID"), ("YYYN", (0, 0, 9), "INVALID_COST_BASIS"),
             ("YYN-", (3, 1, -9), "INVALID_COST_BASIS"), ("YN--", (3, 4, 9), "INVALID_RESERVATION"),
             ("N---", (-3, 0, 0), "INVALID_QUANTITY")],
    # quantity valid | enough free shares
    "US11": [("YY", (6, 0, 6), 0), ("YN", (6, 1, 6), "INSUFFICIENT_SHARES"),
             ("N-", (6, 0, -6), "INVALID_QUANTITY")],
    # quantity valid | within the reservation
    "US12": [("YY", (6, 6, 6), 6), ("YN", (6, 5, 6), "RELEASE_EXCEEDS_RESERVED"),
             ("N-", (6, 6, 0), "INVALID_QUANTITY")],
    # quantity ok | price ok | fee ok
    "US22": [("YYY", (2, 2, 10, 3), (4, 223)), ("YYN", (2, 2, 10, -3), "INVALID_FEE"),
             ("YN-", (2, 2, -10, 3), "INVALID_PRICE"), ("N--", (2, -2, 10, 3), "INVALID_QUANTITY")],
    # quantity ok | price ok | enough free shares | sells the whole holding
    "US23": [("YYY", (4, 0, 400, 4, 150, 0), (0, 0, 200)), ("YYN", (4, 0, 400, 2, 150, 0), (2, 200, 100)),
             ("YN-", (4, 1, 400, 4, 150, 0), "INSUFFICIENT_SHARES"),
             ("N--", (4, 0, 400, -4, 150, 0), "INVALID_QUANTITY"),
             ("price not ok", (4, 0, 400, 4, 0, 0), "INVALID_PRICE")],
    # quantity ok | price ok | fee ok | cost ok
    "US24": [("YYYY", (2, 50, 1, 80), 19), ("YYYN", (2, 50, 1, -80), "INVALID_COST_BASIS"),
             ("YYN-", (2, 50, -1, 80), "INVALID_FEE"), ("YN--", (2, -50, 1, 80), "INVALID_PRICE"),
             ("N---", (-2, 50, 1, 80), "INVALID_QUANTITY")],
    # quantity ok | price ok
    "US34": [("YY", (7, 3), 21), ("YN", (7, -3), "INVALID_PRICE"), ("N-", (-7, 3), "INVALID_QUANTITY")],
    # price ok | holding not empty
    "US35": [("YY", (2, 10, 6), 2), ("YN", (0, 0, 6), 0), ("N-", (2, 10, 0), "INVALID_PRICE")],
    # cash ok | holdings valid | has holdings | quote available
    "US36": [("YYY", (9, 2, "quoted"), (200, 209)), ("YYN", (9, 2, "not quoted"), "MISSING_QUOTE"),
             ("YN-", (9, 0, "not quoted"), (0, 9)), ("N--", (-9, 2, "quoted"), "INVALID_AMOUNT"),
             ("holding not valid", (9, -1, "quoted"), "INVALID_QUANTITY")],
    # values ok | invested base non-zero | gain negative
    "US46": [("YYY", (400, 300, 0), -2500), ("YYN", (400, 500, 0), 2500),
             ("YN-", (0, 0, -5), "UNDEFINED_RETURN"), ("N--", (400, -1, 0), "INVALID_AMOUNT")],
    # values ok | total non-zero | has stock
    "US47": [("YYY", (1, 3, 0), (("ACME", 7500), ("CASH", 2500))), ("YYN", (4, 0, 0), (("CASH", 10_000),)),
             ("YN-", (0, 0, 0), ()), ("N--", (4, 0, -1), "INVALID_AMOUNT")],
    # type filter valid | date range ordered | rows match | filter given
    "US48": [("YYY", ("DEPOSIT", None, True, 0, True, 40), (1, 100_000, 0)),
             ("YYN", ("BUY", "BOLT", True, 0, True, 40), (0, 0, 0)),
             ("YN-", ("BUY", None, True, 40, True, 0), "INVALID_FILTER"),
             ("N--", ("LOAN", None, NO, 0, NO, 0), "INVALID_FILTER"),
             ("no filter given", (None, None, NO, 0, NO, 0), (2, 89_900, 100)),
             ("symbol given", (None, "ACME", NO, 0, NO, 0), (1, -10_100, 100)),
             ("start excludes a row", (None, None, True, 15, NO, 0), (1, -10_100, 100)),
             ("end excludes a row", (None, None, NO, 0, True, 15), (1, 100_000, 0))],
}

test_case = table_tests(SUBJECTS, TABLES)
