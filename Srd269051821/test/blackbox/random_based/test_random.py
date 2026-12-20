"""Sai Ram Devarasetty: seeded random testing (black box)."""
import random

from Srd269051821.test.subjects import SUBJECTS
from smts import market
from smts.models import Quote, TradingError
from testing_support.builders import state
from testing_support.cases import random_tests

test_random = random_tests(SUBJECTS, seed=2202, rounds=60)


def test_random_tick_sequences_keep_history_valid():
    """Whatever ticks arrive, history stays ordered and matches the quote."""
    for seed in range(40):
        rng = random.Random(seed)
        trading = state()
        for _ in range(50):
            trading.now += rng.randint(0, 5)
            try:
                market.apply_price_tick(trading, "ACME", rng.randint(-50, 5000),
                                        trading.now - rng.randint(0, 3))
            except TradingError:
                pass
            rows = trading.history["ACME"]
            assert market.validate_price_history(rows) == len(rows)
            assert rows[-1] == [trading.quotes["ACME"].updated_at,
                                trading.quotes["ACME"].price]


def test_random_filters_return_an_ordered_subset():
    for seed in range(40):
        rng = random.Random(seed)
        quotes = [Quote(f"S{n}", rng.randint(1, 100), rng.random() < 0.7)
                  for n in range(8)]
        low, high = sorted((rng.randint(0, 100), rng.randint(0, 100)))
        rows = market.filter_quotes(quotes, low, high, True, "price")
        assert [q.price for q in rows] == sorted(q.price for q in rows)
        assert {q.symbol for q in rows} == {
            q.symbol for q in quotes if q.active and low <= q.price <= high}
