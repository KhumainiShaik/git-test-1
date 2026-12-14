"""A *subject* describes one user-story function so every technique can drive it.

``run`` calls the real function with plain arguments and reports what happened.
``spec`` is an independent statement of the expected behaviour, written from the
acceptance criteria and not from the implementation.
"""
from dataclasses import dataclass
from typing import Callable

from smts.models import TradingError


@dataclass(frozen=True)
class Int:
    low: int
    high: int


@dataclass(frozen=True)
class Choice:
    options: tuple


class Bool:
    pass


@dataclass
class Subject:
    story: str
    function: Callable
    params: dict
    run: Callable
    spec: Callable
    outcomes: tuple
    assume: Callable = lambda values: []


def choice(*options):
    return Choice(tuple(options))


def label(result):
    """Reduce a run result to the outcome class used for path coverage."""
    if isinstance(result, bool):
        return str(result).upper()
    return result if isinstance(result, str) else "OK"


def attempt(trading, action):
    """Run an action. A rejection must report a code and change nothing."""
    before = repr(trading)
    try:
        return action()
    except TradingError as error:
        assert repr(trading) == before, f"state changed although {error.code}"
        return error.code


def rejected(action):
    """For pure functions: return the value or the rejection code."""
    try:
        return action()
    except TradingError as error:
        return error.code
