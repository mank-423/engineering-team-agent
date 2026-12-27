```python
import unittest

from portfolio_service import (
    AccountNotFoundError,
    InsufficientFundsError,
    InsufficientHoldingsError,
    InvalidTransactionError,
    PortfolioService,
)
from price_provider import get_test_share_price, get_share_price


class PortfolioServiceTests(unittest.TestCase):
    def setUp(self):
        self.service = PortfolioService(price_fn=get_test_share_price)
        self.account_id = self.service.create_account("Alice", 1000.0)

    def test_create_account(self):
        summary = self.service.get_account_summary(self.account_id)
        self.assertEqual(summary["owner_name"], "Alice")
        self.assertEqual(summary["cash_balance"], 1000.0)
        self.assertEqual(summary["initial_deposit"], 1000.0)
        self.assertEqual(summary["transaction_count"], 1)

    def test_reject_non_positive_initial_deposit(self):
        with self.assertRaises(InvalidTransactionError):
            self.service.create_account("Bob", 0)
        with self.assertRaises(InvalidTransactionError):
            self.service.create_account("Bob", -1)

    def test_deposit_success(self):
        tx = self.service.deposit(self.account_id, 250.0)
        self.assertEqual(tx.cash_delta, 250.0)
        self.assertEqual(self.service.get_account_summary(self.account_id)["cash_balance"], 1250.0)

    def test_withdraw_success(self):
        tx = self.service.withdraw(self.account_id, 200.0)
        self.assertEqual(tx.cash_delta, -200.0)
        self.assertEqual(self.service.get_account_summary(self.account_id)["cash_balance"], 800.0)

    def test_withdraw_rejected_when_exceeding_balance(self):
        with self.assertRaises(InsufficientFundsError):
            self.service.withdraw(self.account_id, 2000.0)

    def test_reject_non_positive_deposit_or_withdrawal(self):
        with self.assertRaises(InvalidTransactionError):
            self.service.deposit(self.account_id, -1)
        with self.assertRaises(InvalidTransactionError):
            self.service.withdraw(self.account_id, 0)

    def test_buy_shares_success(self):
        tx = self.service.buy_shares(self.account_id, "AAPL", 2)
        holdings = self.service.get_holdings(self.account_id)
        self.assertEqual(holdings["AAPL"], 2)
        self.assertEqual(tx.symbol, "AAPL")
        self.assertEqual(tx.unit_price, 190.0)
        self.assertEqual(self.service.get_account_summary(self.account_id)["cash_balance"], 620.0)

    def test_buy_rejected_when_cash_insufficient(self):
        with self.assertRaises(InsufficientFundsError):
            self.service.buy_shares(self.account_id, "TSLA", 10)

    def test_sell_shares_success(self):
        self.service.buy_shares(self.account_id, "AAPL", 2)
        tx = self.service.sell_shares(self.account_id, "AAPL", 1)
        self.assertEqual(tx.cash_delta, 190.0)
        self.assertEqual(self.service.get_holdings(self.account_id)["AAPL"], 1)

    def test_sell_rejected_when_holdings_insufficient(self):
        with self.assertRaises(InsufficientHoldingsError):
            self.service.sell_shares(self.account_id, "AAPL", 1)

    def test_reject_non_positive_quantity(self):
        with self.assertRaises(InvalidTransactionError):
            self.service.buy_shares(self.account_id, "AAPL", 0)
        with self.assertRaises(InvalidTransactionError):
            self.service.sell_shares(self.account_id, "AAPL", -1)

    def test_reject_unknown_symbol(self):
        with self.assertRaises(ValueError):
            self.service.buy_shares(self.account_id, "XXXX", 1)

    def test_portfolio_value_and_profit_loss(self):
        self.service.buy_shares(self.account_id, "AAPL", 2)
        expected_value = 620.0 + (2 * 190.0)
        self.assertEqual(self.service.get_portfolio_value(self.account_id), expected_value)
        self.assertEqual(self.service.get_profit_loss(self.account_id), expected_value - 1000.0)

    def test_transaction_history_ordering(self):
        self.service.deposit(self.account_id, 100.0)
        self.service.buy_shares(self.account_id, "GOOGL", 1)
        history = self.service.get_transaction_history(self.account_id)
        self.assertEqual([t.transaction_type for t in history], ["deposit", "deposit", "buy"])
        self.assertEqual(history[0].notes, "initial deposit")

    def test_account_not_found(self):
        with self.assertRaises(AccountNotFoundError):
            self.service.get_holdings("missing")

    def test_price_provider(self):
        self.assertEqual(get_share_price("aapl"), 190.0)
        self.assertEqual(get_test_share_price("TSLA"), 250.0)
        with self.assertRaises(ValueError):
            get_test_share_price("NOPE")


if __name__ == "__main__":
    unittest.main()
```