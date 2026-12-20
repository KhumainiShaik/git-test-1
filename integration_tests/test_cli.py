"""Command-line interface tests (owner: Mokshagna Reddy Inukollu). Input is scripted."""
import random

import pytest

from smts import cli, storage
from smts.models import TradingError

PASSWORD = "Practice123"
LOGIN = ["1", "kim", PASSWORD, "2", "kim", PASSWORD]


def play(tmp_path, *answers, seed=1):
    """Run the interface with the given answers; return (app, printed text)."""
    lines = []
    replies = iter(answers)
    app = cli.App(tmp_path / "state.json", ask=lambda prompt: next(replies),
                  say=lines.append, rng=random.Random(seed))
    app.run()
    return app, "\n".join(lines)


def test_register_login_fund_and_buy_is_saved(tmp_path):
    _, output = play(tmp_path, *LOGIN, "9", "1", "1000", "2", "ACME", "2", "y", "11", "3")
    assert "Executed order 1." in output
    saved = storage.load_state(tmp_path / "state.json")
    assert saved.positions["kim"]["ACME"].quantity == 2
    assert saved.accounts["kim"].cash == 100_000 - 25_100


def test_declined_confirmation_places_nothing(tmp_path):
    app, output = play(tmp_path, *LOGIN, "9", "1", "1000", "2", "ACME", "2", "n")
    assert "Order not placed." in output
    assert not app.state.orders


def test_every_menu_item_runs(tmp_path):
    app, output = play(
        tmp_path, *LOGIN,
        "9", "1", "5000", "9", "2", "100.50", "9", "3", "9", "9",
        "1", "10", "200", "",
        "2", "BOLT", "10", "y", "3", "BOLT", "2", "y",
        "4", "BUY", "CRUX", "10", "5", "100000", "4", "SELL", "BOLT", "4", "90", "",
        "5", "", "12", "3", "11", "", "5", "ALL",
        "6", "4", "6", "99",
        "7", "8", "BUY", "bolt",
        "10", "1", "10", "2", "ACME", "10", "1", "10", "3", "ACME",
        "13", "2", "ACME", "above", "1", "13", "1", "ACME", "1", "13", "3",
        "14", "30", "", "14", "30", "ACME 130", "14", "10080", "",
        "99", "11", "3")
    for expected in ("Reconciled.", "Order amended.", "Order cancelled", "UNKNOWN_ORDER",
                     "Alert saved.", "SMA(1)", "TRIGGERED", "Return on net deposits",
                     "Your watchlist is empty.", "Please choose a number from 1 to 15."):
        assert expected in output, expected
    assert app.user is None


def test_expiring_limit_order_is_placed_with_a_deadline(tmp_path):
    app, _ = play(tmp_path, *LOGIN, "9", "1", "100", "4", "BUY", "CRUX", "1", "5", "20",
                  "14", "60", "")
    assert app.state.orders[1].status in ("EXPIRED", "EXECUTED")


def test_change_password_then_close_the_account(tmp_path):
    app, output = play(tmp_path, *LOGIN, "15", "1", PASSWORD, "Changed123",
                       "15", "2", "Changed123", "2", "kim", "Changed123", "3")
    assert "Password changed." in output and "Account closed." in output
    assert "ACCOUNT_INACTIVE" in output


@pytest.mark.parametrize("answers, message", [
    (["7"], "Please choose 1, 2 or 3."),
    (["2", "nobody", "x"], "INVALID_CREDENTIALS"),
    (LOGIN + ["9", "1", "abc"], "INVALID_AMOUNT"),
    (LOGIN + ["2", "ACME", "two"], "INVALID_NUMBER"),
    (LOGIN + ["14", "0"], "INVALID_TIME"),
    (LOGIN + ["14", "5", "ACME"], "INVALID_PRICE"),
    (LOGIN + ["15", "9", "x"], "Enter your choice"),
])
def test_bad_input_is_reported_and_the_session_continues(tmp_path, answers, message):
    prompts = []
    replies = iter(answers)

    def ask(prompt):
        prompts.append(prompt)
        return next(replies)

    lines = []
    cli.App(tmp_path / "s.json", ask=ask, say=lines.append).run()
    assert message in "\n".join(lines + prompts)
    assert lines[-1] == "\nSession closed."


def test_failed_save_keeps_the_previous_state(tmp_path, monkeypatch):
    app, _ = play(tmp_path, *LOGIN)

    def fail(state, path):
        raise TradingError("STORAGE_ERROR", "disk full")

    monkeypatch.setattr(cli.storage, "save_state", fail)
    with pytest.raises(TradingError):
        app.commit(lambda s: cli.accounts.deposit_cash(s, "kim", 100))
    assert app.state.accounts["kim"].cash == 0


@pytest.mark.parametrize("text, pence", [("12", 1200), ("12.5", 1250), (" 0.07 ", 7)])
def test_parse_money(text, pence):
    assert cli.parse_money(text) == pence


@pytest.mark.parametrize("text", ["", "-1", "1.234", "£5"])
def test_parse_money_rejects(text):
    with pytest.raises(TradingError):
        cli.parse_money(text)


def test_demo_runs_without_touching_saved_data(capsys):
    assert cli.main(["--demo"]) == 0
    assert "Order 2 executed." in capsys.readouterr().out


def test_main_starts_and_exits(tmp_path, monkeypatch):
    monkeypatch.setattr("builtins.input", lambda prompt: "3")
    assert cli.main(["--data", str(tmp_path / "s.json")]) == 0


def test_main_reports_a_corrupted_file(tmp_path, capsys):
    path = tmp_path / "s.json"
    path.write_text("broken", encoding="utf-8")
    assert cli.main(["--data", str(path)]) == 1
    assert "CORRUPTED_STATE" in capsys.readouterr().out
    assert path.read_text(encoding="utf-8") == "broken"


def test_empty_portfolio_sold_out_holding_and_closed_market(tmp_path):
    app, output = play(
        tmp_path, *LOGIN, "5", "", "7",             # no orders, nothing deposited
        "9", "1", "500", "2", "CRUX", "5", "y", "3", "CRUX", "5", "y",
        "7",                                        # a holding with no shares left
        "14", "600", "",                            # Monday evening: no price ticks
        "14", "1", "")
    assert "No matching orders." in output
    assert "Time is now Mon 19:00 (POST_MARKET)." in output
    assert app.state.quotes["ACME"].updated_at == 540
