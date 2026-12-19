"""End-to-end trading workflows from the project plan (owned by the whole team)."""
import pytest

from smts import accounts, market, orders, portfolio, storage
from smts.models import BUY, SELL, TradingError


@pytest.fixture
def trading():
    state = storage.default_state()
    accounts.register_account(state, "trader", "Practice123")
    accounts.deposit_cash(state, "trader", 500_000)
    return state


def cash(state):
    account = state.accounts["trader"]
    return account.cash, account.reserved_cash


def tick(state, symbol, price):
    state.now += 1
    market.apply_price_tick(state, symbol, price, state.now)


def test_deposit_buy_sell_and_realise_profit(trading):
    orders.place_market_order(trading, "trader", "ACME", BUY, 10)
    tick(trading, "ACME", 13_000)
    orders.place_market_order(trading, "trader", "ACME", SELL, 10)
    report = portfolio.generate_transaction_report(trading.transactions, "trader")
    # bought 125,000 + 125 fee, sold 130,000 - 130 fee
    assert report["realized_pnl"] == 4_745
    assert cash(trading) == (504_745, 0)


def test_limit_order_cancellation_restores_cash(trading):
    order = orders.place_limit_order(trading, "trader", "BOLT", BUY, 20, 4_000)
    assert cash(trading) == (500_000, 80_100)
    orders.cancel_order(trading, "trader", order.order_id)
    assert cash(trading) == (500_000, 0)


def test_purchase_reserve_shares_and_sell(trading):
    orders.place_market_order(trading, "trader", "CRUX", BUY, 100)
    order = orders.place_limit_order(trading, "trader", "CRUX", SELL, 40, 900)
    assert trading.find_position("trader", "CRUX").available == 60
    tick(trading, "CRUX", 910)
    assert orders.process_pending_orders(trading) == [order.order_id]
    position = trading.find_position("trader", "CRUX")
    assert (position.quantity, position.reserved) == (60, 0)


def test_save_restart_and_restore(trading, tmp_path):
    orders.place_market_order(trading, "trader", "ACME", BUY, 2)
    orders.place_limit_order(trading, "trader", "BOLT", BUY, 5, 4_000)
    path = storage.save_state(trading, tmp_path / "state.json")
    restored = storage.load_state(path)
    assert storage.to_dict(restored) == storage.to_dict(trading)
    assert accounts.authenticate_user(restored, "trader", "Practice123")


@pytest.mark.parametrize("symbol, side, quantity", [
    ("ACME", BUY, 10_000), ("ACME", SELL, 1), ("EMBR", BUY, 1), ("NONE", BUY, 1),
    ("ACME", BUY, 0),
])
def test_rejected_order_changes_nothing(trading, symbol, side, quantity):
    before = storage.to_dict(trading)
    with pytest.raises(TradingError):
        orders.place_market_order(trading, "trader", symbol, side, quantity)
    assert storage.to_dict(trading) == before


def test_failed_execution_rolls_back_every_record(trading, monkeypatch):
    """A failure after the holding has changed must leave no partial trade."""
    before = storage.to_dict(trading)

    def explode(*args, **kwargs):
        raise TradingError("SIMULATED_FAILURE")

    monkeypatch.setattr(orders, "Transaction", explode)
    with pytest.raises(TradingError, match="SIMULATED_FAILURE"):
        orders.place_market_order(trading, "trader", "ACME", BUY, 3)
    assert storage.to_dict(trading) == before


def test_orders_wait_over_the_weekend_then_expire(trading):
    order = orders.place_limit_order(
        trading, "trader", "BOLT", BUY, 1, 4_000, trading.now + 3 * 1440)
    trading.now += 5 * 1440          # Saturday, past the expiry
    assert orders.process_pending_orders(trading) == []
    assert order.status == "EXPIRED"
    assert cash(trading) == (500_000, 0)


def test_account_can_close_only_when_empty(trading):
    with pytest.raises(TradingError, match="HAS_FUNDS"):
        accounts.close_account(trading, "trader", "Practice123")
    accounts.withdraw_cash(trading, "trader", 500_000)
    accounts.close_account(trading, "trader", "Practice123")
    with pytest.raises(TradingError, match="ACCOUNT_INACTIVE"):
        accounts.authenticate_user(trading, "trader", "Practice123")
