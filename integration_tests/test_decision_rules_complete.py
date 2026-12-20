"""Guard: every outcome in a story's specification needs a decision-table rule."""
import importlib

import pytest

from testing_support.subject import label
from testing_support.team import LOGINS

CASES = [
    (member, story)
    for member in LOGINS
    for story in importlib.import_module(f"{member}.test.subjects").SUBJECTS
]


@pytest.mark.parametrize("member, story", CASES)
def test_every_outcome_has_a_rule(member, story):
    subject = importlib.import_module(f"{member}.test.subjects").SUBJECTS[story]
    rules = importlib.import_module(
        f"{member}.test.blackbox.decision_table.test_decisions").TABLES[story]
    covered = {label(expected) for _, _, expected in rules}
    assert not set(subject.outcomes) - covered
