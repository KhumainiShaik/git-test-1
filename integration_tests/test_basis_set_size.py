"""Guard: each function needs at least V(G) basis-path inputs."""
import importlib
import inspect
import textwrap

import pytest
from radon.complexity import cc_visit

CASES = [
    (member, story)
    for member in (1, 2, 3, 4)
    for story in importlib.import_module(f"member{member}_id.test.subjects").SUBJECTS
]


@pytest.mark.parametrize("member, story", CASES)
def test_basis_set_is_large_enough(member, story):
    subject = importlib.import_module(f"member{member}_id.test.subjects").SUBJECTS[story]
    rows = importlib.import_module(
        f"member{member}_id.test.whitebox.basis_path.test_basis_paths").TABLES[story]
    complexity = cc_visit(textwrap.dedent(inspect.getsource(subject.function)))[0].complexity
    assert len(rows) >= complexity
    assert len({repr(args) for _, args, _ in rows}) == len(rows), "duplicate inputs"
