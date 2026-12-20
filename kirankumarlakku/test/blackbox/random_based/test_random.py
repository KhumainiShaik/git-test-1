"""Kiran Reddy Lakku: seeded random testing (black box)."""
import random

from kirankumarlakku.test.subjects import SUBJECTS
from smts import portfolio
from smts.models import Position, TradingError
from testing_support.cases import random_tests

test_random = random_tests(SUBJECTS, seed=4404, rounds=80)


def test_random_trading_reconciles_cash_cost_and_profit():
    """cash + remaining cost = starting cash + realised profit, after every trade."""
    for seed in range(40):
        rng = random.Random(seed)
        position, cash = Position("ACME"), 1_000_000
        for step in range(60):
            quantity, price = rng.randint(-2, 40), rng.randint(1, 500)
            fee = rng.randint(0, 200)
            action = rng.choice(["buy", "sell", "reserve", "release"])
            try:
                if action == "buy":
                    portfolio.apply_buy_fill(position, quantity, price, fee)
                    cash -= quantity * price + fee
                elif action == "sell":
                    portfolio.apply_sell_fill(position, quantity, price, fee)
                    cash += quantity * price - fee
                elif action == "reserve":
                    portfolio.reserve_shares(position, quantity)
                else:
                    portfolio.release_shares(position, quantity)
            except TradingError:
                pass
            portfolio.validate_position(position)
            assert cash + position.cost_basis == 1_000_000 + position.realized_pnl, (seed, step)
