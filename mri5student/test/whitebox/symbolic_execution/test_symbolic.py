"""Mokshagna Reddy Inukollu: symbolic execution of all 12 functions (white box).

Z3 enumerates every feasible path through the real code. Each path condition is
solved for concrete inputs, which are replayed and compared with the
specification. Trees and path tables: docs/symbolic_execution/.
"""
from mri5student.test.subjects import SUBJECTS
from testing_support.generated import symbolic_tests

test_symbolic = symbolic_tests(SUBJECTS)
