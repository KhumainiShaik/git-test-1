"""Turn readable case tables into pytest tests."""
import random
from itertools import product

import pytest

from .subject import Bool, Choice, Int


def table_tests(subjects, tables):
    """Rows are (description, arguments, expected result)."""
    params = [
        pytest.param(subjects[story], args, expected,
                     id=f"{story}-{number:02d}-{description}")
        for story, rows in tables.items()
        for number, (description, args, expected) in enumerate(rows, start=1)
    ]

    @pytest.mark.parametrize("subject, args, expected", params)
    def test_case(subject, args, expected):
        actual = subject.run(*args)
        assert actual == expected
        assert isinstance(actual, bool) == isinstance(expected, bool)

    return test_case


class Error:
    """A category choice that is tried once, with every other category normal."""

    def __init__(self, value):
        self.value = value


def frames(categories):
    """Category-partition test frames with the usual [error] constraint."""
    normal = [[c for c in values if not isinstance(c, Error)] for values in categories]
    result = [tuple(frame) for frame in product(*normal)]
    for index, values in enumerate(categories):
        for item in values:
            if isinstance(item, Error):
                frame = [choices[0] for choices in normal]
                frame[index] = item.value
                result.append(tuple(frame))
    return result


def partition_tests(subjects, categories):
    params = [
        pytest.param(subjects[story], frame, id=f"{story}-frame{number:03d}")
        for story, values in categories.items()
        for number, frame in enumerate(frames(values), start=1)
    ]

    @pytest.mark.parametrize("subject, frame", params)
    def test_frame(subject, frame):
        assert subject.run(*frame) == subject.spec(*frame)

    return test_frame


def sample(subject, rng):
    """Draw arguments, favouring the edges of each domain, within assumptions."""
    for _ in range(1000):
        values = {}
        for name, domain in subject.params.items():
            if isinstance(domain, Int):
                edges = [domain.low, domain.high, 0, 1]
                edges = [e for e in edges if domain.low <= e <= domain.high]
                values[name] = (rng.choice(edges) if rng.random() < 0.3
                                else rng.randint(domain.low, domain.high))
            elif isinstance(domain, Choice):
                values[name] = rng.choice(domain.options)
            else:
                assert domain is Bool
                values[name] = rng.random() < 0.5
        if all(subject.assume(values)):
            return tuple(values.values())
    raise AssertionError(f"{subject.story}: no valid sample found")


def random_tests(subjects, seed, rounds=80):
    """Seeded random testing against the specification."""

    @pytest.mark.parametrize("story", list(subjects))
    def test_random(story):
        subject = subjects[story]
        rng = random.Random(f"{seed}-{story}")
        for number in range(rounds):
            args = sample(subject, rng)
            assert subject.run(*args) == subject.spec(*args), (
                f"seed {seed}, round {number}, arguments {args!r}")

    return test_random
