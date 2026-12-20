"""Mokshagna Reddy Inukollu: seeded random testing (black box)."""
import random

from mri5student.test.subjects import SUBJECTS
from smts import accounts
from smts.models import TradingError
from testing_support.builders import account, state
from testing_support.cases import random_tests

test_random = random_tests(SUBJECTS, seed=1101, rounds=60)


def test_random_cash_sequences_keep_the_invariants():
    """Random deposits, withdrawals, holds and releases against a shadow model."""
    for seed in range(40):
        rng = random.Random(seed)
        trading = state(account())
        cash = reserved = 0
        for _ in range(60):
            name = rng.choice(["deposit", "withdraw", "reserve", "release"])
            amount = rng.randint(-10, 3000)
            limit = {"deposit": 10**8, "withdraw": cash - reserved,
                     "reserve": cash - reserved, "release": reserved}[name]
            action = getattr(accounts, f"{name}_cash")
            try:
                action(trading, "alice", amount)
            except TradingError:
                assert not 0 < amount <= limit, (seed, name, amount)
                continue
            assert 0 < amount <= limit, (seed, name, amount)
            cash += {"deposit": amount, "withdraw": -amount}.get(name, 0)
            reserved += {"reserve": amount, "release": -amount}.get(name, 0)
            stored = trading.accounts["alice"]
            assert (stored.cash, stored.reserved_cash) == (cash, reserved)
            assert 0 <= reserved <= cash
