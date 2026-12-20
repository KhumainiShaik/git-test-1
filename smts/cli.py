"""Command-line interface. Owner: Mokshagna Reddy Inukollu.

The interface only parses text, calls the business functions and prints results.
Every change is applied to a copy, saved, and only then published.
"""
import argparse
import getpass
import random
import re
import tempfile
from copy import deepcopy
from pathlib import Path

from . import accounts, market, orders, portfolio, storage
from .models import (
    BUY, LIMIT, MARKET, MINUTES_PER_DAY, PENDING, SELL, Alert, TradingError,
    split_time,
)

DEFAULT_DATA = Path(__file__).resolve().parent.parent / "data" / "trading_state.json"
DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")

MENU = """
========================================
       STOCK MARKET TRADING SYSTEM
========================================

1. View market prices
2. Buy stocks
3. Sell stocks
4. Place limit order
5. View pending orders
6. Cancel order
7. View portfolio
8. View transaction history
9. Manage virtual funds
10. Manage watchlist
11. Logout
12. Amend limit order
13. Price analysis and alerts
14. Advance simulated time
15. Account settings
"""


def parse_money(text):
    """Turn '12', '12.5' or '12.50' pounds into pence."""
    match = re.fullmatch(r"\s*(\d{1,9})(?:\.(\d{1,2}))?\s*", text)
    if not match:
        raise TradingError("INVALID_AMOUNT", "enter pounds such as 25 or 25.50")
    return int(match[1]) * 100 + int((match[2] or "0").ljust(2, "0"))


def parse_whole(text):
    """Turn a whole-number entry into an int."""
    if not re.fullmatch(r"\s*\d{1,9}\s*", text):
        raise TradingError("INVALID_NUMBER", "enter a whole number")
    return int(text)


def money(pence):
    sign = "-" if pence < 0 else ""
    return f"{sign}£{abs(pence) // 100:,}.{abs(pence) % 100:02d}"


def clock(now):
    weekday, minute = split_time(now)
    session = market.classify_market_session(weekday, minute)
    return f"{DAYS[weekday]} {minute // 60:02d}:{minute % 60:02d} ({session})"


class App:
    """One interactive session over a single saved trading state."""

    def __init__(self, path, ask=None, say=None, ask_secret=None, rng=None):
        self.path = Path(path)
        self.ask = ask or input
        self.say = say or print
        self.ask_secret = ask_secret or self.ask
        self.rng = rng or random.Random()
        self.state = storage.load_state(self.path)
        self.user = None

    def commit(self, action):
        """Run a change on a draft, save it and publish it only if both succeed."""
        draft = deepcopy(self.state)
        result = action(draft)
        storage.save_state(draft, self.path)
        self.state = draft
        return result

    def run(self):
        try:
            while True:
                if self.user is None:
                    if not self.welcome():
                        return
                else:
                    self.main_menu()
        except (EOFError, KeyboardInterrupt, StopIteration):
            self.say("\nSession closed.")

    def guard(self, action):
        try:
            action()
        except TradingError as error:
            self.say(f"Rejected: {error}")

    def welcome(self):
        self.say("\n1. Register\n2. Login\n3. Exit")
        choice = self.ask("Enter your choice: ").strip()
        if choice == "3":
            return False
        if choice not in ("1", "2"):
            self.say("Please choose 1, 2 or 3.")
            return True
        self.guard(self.register if choice == "1" else self.login)
        return True

    def register(self):
        name = self.ask("New username (3-20 letters, digits, _): ").strip()
        password = self.ask_secret("New password (8+, a letter and a digit): ")
        self.commit(lambda s: accounts.register_account(s, name, password))
        self.say("Account created. You can now log in.")

    def login(self):
        name = self.ask("Username: ").strip()
        password = self.ask_secret("Password: ")
        self.user = accounts.authenticate_user(self.state, name, password).username
        self.say(f"Welcome, {self.user}.")

    def main_menu(self):
        account = accounts.find_account(self.state, self.user)
        self.say(MENU)
        self.say(f"{clock(self.state.now)} | available {money(account.available_cash)}")
        choice = self.ask("Enter your choice: ").strip()
        actions = {
            "1": self.prices, "2": lambda: self.trade(BUY),
            "3": lambda: self.trade(SELL), "4": self.limit_order,
            "5": self.pending, "6": self.cancel, "7": self.show_portfolio,
            "8": self.history, "9": self.funds, "10": self.watchlist,
            "11": self.logout, "12": self.amend, "13": self.analysis,
            "14": self.advance, "15": self.settings,
        }
        if choice not in actions:
            self.say("Please choose a number from 1 to 15.")
            return
        self.guard(actions[choice])

    def logout(self):
        self.say("Logged out.")
        self.user = None

    def show_quotes(self, quotes):
        for quote in quotes:
            opening = self.state.history[quote.symbol][0][1]
            change = market.calculate_price_change(opening, quote.price) / 100
            status = "" if quote.active else "  (inactive)"
            self.say(f"  {quote.symbol:5} {money(quote.price):>12} {change:+7.2f}%{status}")

    def prices(self):
        low = self.ask("Minimum price (blank for none): ").strip()
        high = self.ask("Maximum price (blank for none): ").strip()
        order = self.ask("Sort by symbol or price [symbol]: ").strip() or "symbol"
        self.show_quotes(market.filter_quotes(
            self.state.quotes.values(), parse_money(low) if low else None,
            parse_money(high) if high else None, False, order))

    def trade(self, side):
        symbol = self.ask("Symbol: ")
        quantity = parse_whole(self.ask("Quantity: "))
        quote = market.get_quote(self.state, symbol)
        value = orders.calculate_order_value(quantity, quote.price, side)
        self.say(f"{side} {quantity} {quote.symbol} at {money(quote.price)}: "
                 f"fee {money(value['fee'])}, total {money(value['total'])}")
        if self.ask("Confirm (y/n): ").strip().lower() != "y":
            self.say("Order not placed.")
            return
        order = self.commit(lambda s: orders.place_market_order(
            s, self.user, symbol, side, quantity))
        self.say(f"Executed order {order.order_id}.")

    def limit_order(self):
        side = self.ask("BUY or SELL: ").strip().upper()
        symbol = self.ask("Symbol: ")
        quantity = parse_whole(self.ask("Quantity: "))
        limit = parse_money(self.ask("Limit price: "))
        minutes = self.ask("Expires after how many minutes (blank for never): ").strip()
        expires = self.state.now + parse_whole(minutes) if minutes else None
        order = self.commit(lambda s: orders.place_limit_order(
            s, self.user, symbol, side, quantity, limit, expires))
        self.say(f"Pending order {order.order_id} placed.")

    def own_orders(self):
        return [o for o in self.state.orders.values() if o.username == self.user]

    def pending(self):
        status = self.ask("Status (blank for PENDING, ALL for every order): ")
        status = status.strip().upper() or PENDING
        rows = orders.filter_orders(
            self.own_orders(), None if status == "ALL" else status)
        for o in rows:
            price = money(o.limit_price) if o.order_type == LIMIT else MARKET
            self.say(f"  #{o.order_id} {o.side} {o.quantity} {o.symbol} "
                     f"at {price} {o.status}")
        if not rows:
            self.say("No matching orders.")

    def cancel(self):
        number = parse_whole(self.ask("Order number: "))
        self.commit(lambda s: orders.cancel_order(s, self.user, number))
        self.say("Order cancelled and reservation released.")

    def amend(self):
        number = parse_whole(self.ask("Order number: "))
        quantity = self.ask("New quantity (blank to keep): ").strip()
        limit = self.ask("New limit price (blank to keep): ").strip()
        quantity = parse_whole(quantity) if quantity else None
        limit = parse_money(limit) if limit else None
        self.commit(lambda s: orders.amend_limit_order(
            s, self.user, number, quantity, limit))
        self.say("Order amended.")

    def show_portfolio(self):
        account = accounts.find_account(self.state, self.user)
        held = self.state.positions.get(self.user, {})
        values = {}
        for symbol, position in sorted(held.items()):
            if not position.quantity:
                continue
            price = self.state.quotes[symbol].price
            values[symbol] = portfolio.calculate_market_value(position.quantity, price)
            gain = portfolio.calculate_unrealized_pnl(position, price)
            self.say(f"  {symbol:5} {position.quantity} shares "
                     f"({position.reserved} reserved) value {money(values[symbol])} "
                     f"unrealised {money(gain)}")
        total = portfolio.calculate_portfolio_value(
            account.cash, held, self.state.quotes)
        self.say(f"Cash {money(total['cash'])}  Holdings {money(total['holdings'])}  "
                 f"Equity {money(total['equity'])}")
        flows = sum(t.amount for t in self.state.transactions
                    if t.username == self.user
                    and t.kind in ("DEPOSIT", "WITHDRAWAL"))
        if flows > 0:
            gained = portfolio.calculate_return(0, total["equity"], flows)
            self.say(f"Return on net deposits: {gained / 100:+.2f}%")
        for name, share in portfolio.calculate_asset_allocation(
                account.cash, values).items():
            self.say(f"  {name:5} {share / 100:6.2f}%")

    def history(self):
        kind = self.ask("Type DEPOSIT/WITHDRAWAL/BUY/SELL (blank for all): ")
        symbol = self.ask("Symbol (blank for all): ")
        report = portfolio.generate_transaction_report(
            self.state.transactions, self.user, kind.strip().upper() or None,
            symbol.strip().upper() or None)
        for t in report["rows"]:
            self.say(f"  {clock(t.timestamp)} {t.kind} {t.symbol} "
                     f"{t.quantity or ''} {money(t.amount)}")
        self.say(f"{report['count']} rows | fees {money(report['total_fees'])} | "
                 f"realised {money(report['realized_pnl'])} | "
                 f"net cash {money(report['net_cash'])}")

    def funds(self):
        choice = self.ask("1 Deposit, 2 Withdraw, 3 Reconcile reservations: ").strip()
        if choice == "3":
            difference = self.commit(lambda s: accounts.reconcile_cash(s, self.user))
            self.say(f"Reconciled. Adjustment {money(difference)}.")
            return
        if choice not in ("1", "2"):
            self.say("Nothing changed.")
            return
        amount = parse_money(self.ask("Amount: "))
        move = accounts.deposit_cash if choice == "1" else accounts.withdraw_cash
        balance = self.commit(lambda s: move(s, self.user, amount))
        self.say(f"Cash balance {money(balance)}.")

    def watchlist(self):
        choice = self.ask("1 View, 2 Add, 3 Remove: ").strip()
        if choice in ("2", "3"):
            symbol = self.ask("Symbol: ")
            change = (market.add_watchlist_symbol if choice == "2"
                      else market.remove_watchlist_symbol)
            self.commit(lambda s: change(s, self.user, symbol))
        watched = self.state.watchlists.get(self.user, [])
        self.show_quotes(self.state.quotes[s] for s in watched)
        if not watched:
            self.say("Your watchlist is empty.")

    def analysis(self):
        choice = self.ask("1 History and average, 2 Add alert, 3 Check alerts: ").strip()
        if choice == "1":
            symbol = market.validate_symbol(self.state, self.ask("Symbol: "))
            prices = [price for _, price in self.state.history[symbol]]
            window = parse_whole(self.ask("Moving-average window: "))
            self.say("  " + ", ".join(money(p) for p in prices[-10:]))
            self.say(f"SMA({window}) = {money(market.calculate_sma(prices, window))}")
        elif choice == "2":
            symbol = market.validate_symbol(self.state, self.ask("Symbol: "))
            condition = self.ask(
                "/".join(market.ALERT_CONDITIONS) + ": ").strip().upper()
            threshold = parse_money(self.ask("Threshold price: "))
            market.evaluate_price_alert(
                condition, threshold, self.state.quotes[symbol].price)
            alert = Alert(symbol, condition, threshold)
            self.commit(lambda s: s.alerts.setdefault(self.user, []).append(alert))
            self.say("Alert saved.")
        else:
            self.check_alerts()

    def check_alerts(self):
        for alert in self.state.alerts.get(self.user, []):
            rows = self.state.history[alert.symbol]
            previous = rows[-2][1] if len(rows) > 1 else None
            fired = market.evaluate_price_alert(
                alert.condition, alert.threshold,
                self.state.quotes[alert.symbol].price, previous)
            state = "TRIGGERED" if fired else "waiting"
            self.say(f"  {alert.symbol} {alert.condition} "
                     f"{money(alert.threshold)}: {state}")

    def advance(self):
        minutes = parse_whole(self.ask("Minutes to advance (1-10080): "))
        if not 1 <= minutes <= 7 * MINUTES_PER_DAY:
            raise TradingError("INVALID_TIME", "advance between 1 minute and 1 week")
        chosen = self.ask("Set a price as SYMBOL PRICE (blank for random): ").split()
        if chosen and len(chosen) != 2:
            raise TradingError("INVALID_PRICE", "enter for example ACME 120.50")

        def step(state):
            state.now += minutes
            if market.classify_market_session(*split_time(state.now)) == "OPEN":
                fixed = {}
                if chosen:
                    symbol = market.validate_symbol(state, chosen[0])
                    fixed[symbol] = parse_money(chosen[1])
                for symbol, quote in list(state.quotes.items()):
                    if quote.active:
                        move = self.rng.randint(-200, 200)  # up to 2 %
                        price = fixed.get(
                            symbol, max(1, quote.price * (10_000 + move) // 10_000))
                        market.apply_price_tick(state, symbol, price, state.now)
            return orders.process_pending_orders(state)

        executed = self.commit(step)
        self.say(f"Time is now {clock(self.state.now)}.")
        for number in executed:
            self.say(f"Order {number} executed.")
        self.check_alerts()

    def settings(self):
        choice = self.ask("1 Change password, 2 Close account: ").strip()
        password = self.ask_secret("Current password: ")
        if choice == "1":
            new = self.ask_secret("New password: ")
            self.commit(lambda s: accounts.change_password(s, self.user, password, new))
            self.say("Password changed.")
        elif choice == "2":
            self.commit(lambda s: accounts.close_account(s, self.user, password))
            self.say("Account closed.")
            self.user = None


DEMO_INPUTS = (
    "1", "demo_user", "Practice123",
    "2", "demo_user", "Practice123",
    "9", "1", "5000",
    "1", "", "", "price",
    "2", "ACME", "10", "y",
    "4", "BUY", "BOLT", "20", "40", "",
    "5", "",
    "14", "15", "BOLT 39.50",
    "3", "ACME", "4", "y",
    "3", "ACME", "100", "y",
    "7",
    "8", "", "",
    "11",
    "3",
)


def demo(say=print):
    """Play a fixed script against a temporary file, so no real data changes."""
    answers = iter(DEMO_INPUTS)

    def ask(prompt):
        answer = next(answers)
        say(prompt + ("********" if "password" in prompt.lower() else answer))
        return answer

    with tempfile.TemporaryDirectory() as folder:
        App(Path(folder) / "demo.json", ask=ask, say=say, rng=random.Random(7)).run()


def main(argv=None):
    parser = argparse.ArgumentParser(description="Offline stock trading simulator")
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA,
                        help="JSON file holding the trading state")
    parser.add_argument("--demo", action="store_true", help="run a scripted example")
    args = parser.parse_args(argv)
    if args.demo:
        demo()
        return 0
    try:
        app = App(args.data, ask_secret=getpass.getpass)
    except TradingError as error:
        print(f"Cannot open {args.data}: {error}")
        return 1
    app.run()
    return 0
