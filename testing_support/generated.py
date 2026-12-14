"""pytest wrappers for symbolic execution and concolic testing."""
import pytest

from .subject import label
from .symbolic import concolic, explore


def symbolic_tests(subjects):
    @pytest.mark.parametrize("story", list(subjects))
    def test_every_symbolic_path(story):
        subject = subjects[story]
        result = explore(subject)
        assert not result.truncated, "path limit reached"
        failures = [(p.args, p.actual, p.expected) for p in result.paths if not p.passed]
        assert not failures
        assert set(subject.outcomes) <= result.outcomes()

    return test_every_symbolic_path


def concolic_tests(subjects, seeds):
    @pytest.mark.parametrize("story", list(subjects))
    def test_concolic_search(story):
        subject = subjects[story]
        iterations, _, truncated = concolic(subject, seeds[story])
        assert not truncated, "iteration limit reached"
        failures = [(i.path.args, i.path.actual, i.path.expected)
                    for i in iterations if not i.path.passed]
        assert not failures
        assert set(subject.outcomes) <= {label(i.path.actual) for i in iterations}

    return test_concolic_search
