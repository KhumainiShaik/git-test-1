"""Bhanu Sai Salveru: seeded random testing (black box)."""
import random

from bss22student.test.subjects import SUBJECTS
from smts import orders
from smts.models import PENDING, TradingError
from testing_support.builders import account, state
from testing_support.cases import random_tests

test_random = random_tests(SUBJECTS, seed=3303, rounds=60)


def test_random_order_sequences_keep_holds_consistent():
    """Random trading must never break cash or share reservations."""
    for seed in range(25):
        rng = random.Random(seed)
        trading = state(account(cash=200_000))
        for step in range(60):
            side = rng.choice(["BUY", "SELL"])
            quantity, limit = rng.randint(-1, 30), rng.randint(500, 1500)
            number = rng.randint(1, trading.next_order_id)
            action = rng.choice([
                lambda: orders.place_market_order(trading, "alice", "ACME", side, quantity),
                lambda: orders.place_limit_order(trading, "alice", "ACME", side, quantity, limit),
                lambda: orders.cancel_order(trading, "alice", number),
                lambda: orders.amend_limit_order(trading, "alice", number, quantity, limit),
                lambda: orders.process_pending_orders(trading),
            ])
            trading.quotes["ACME"].price = rng.randint(500, 1500)
            try:
                action()
            except TradingError:
                pass
            holder = trading.accounts["alice"]
            position = trading.find_position("alice", "ACME")
            waiting = [o for o in trading.orders.values() if o.status == PENDING]
            assert holder.reserved_cash == sum(o.reserved_cash for o in waiting), (seed, step)
            assert 0 <= holder.reserved_cash <= holder.cash, (seed, step)
            assert position.reserved == sum(
                o.quantity for o in waiting if o.side == "SELL"), (seed, step)
            assert 0 <= position.reserved <= position.quantity, (seed, step)
            assert holder.cash == 200_000 + sum(t.amount for t in trading.transactions)
