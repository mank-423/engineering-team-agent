from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
from typing import Callable, Dict, List, Optional

from models import Account, TransactionRecord, TransactionType


class AccountNotFoundError(Exception):
    pass


class InsufficientFundsError(Exception):
    pass


class InsufficientHoldingsError(Exception):
    pass


class InvalidTransactionError(Exception):
    pass


class PortfolioService:
    def __init__(self, price_fn: Callable[[str], float]):
        self.price_fn = price_fn
        self._accounts: Dict[str, Account] = {}
        self._account_seq = 0
        self._transaction_seq = 0

    def _next_account_id(self) -> str:
        self._account_seq += 1
        return f"ACC{self._account_seq:06d}"

    def _next_transaction_id(self) -> int:
        self._transaction_seq += 1
        return self._transaction_seq

    def _get_account(self, account_id: str) -> Account:
        try:
            return self._accounts[account_id]
        except KeyError as exc:
            raise AccountNotFoundError(f"Unknown account_id: {account_id}") from exc

    def _validate_amount(self, amount: float) -> None:
        if amount is None or amount <= 0:
            raise InvalidTransactionError("Amount must be positive")

    def _validate_quantity(self, quantity: int) -> None:
        if quantity is None or int(quantity) != quantity or quantity <= 0:
            raise InvalidTransactionError("Quantity must be a positive integer")

    def _record_transaction(
        self,
        account: Account,
        transaction_type: str,
        symbol: Optional[str],
        quantity: Optional[int],
        unit_price: Optional[float],
        cash_delta: float,
        notes: Optional[str] = None,
    ) -> TransactionRecord:
        record = TransactionRecord(
            transaction_id=self._next_transaction_id(),
            account_id=account.account_id,
            transaction_type=transaction_type,
            symbol=symbol,
            quantity=quantity,
            unit_price=unit_price,
            cash_delta=cash_delta,
            timestamp=datetime.now(timezone.utc).isoformat(),
            notes=notes,
        )
        account.transactions.append(record)
        return record

    def _calculate_market_value(self, holdings: Dict[str, int]) -> float:
        total = 0.0
        for symbol, qty in holdings.items():
            total += qty * self.price_fn(symbol)
        return total

    def create_account(self, owner_name: str, initial_deposit: float) -> str:
        self._validate_amount(initial_deposit)
        account_id = self._next_account_id()
        account = Account(
            account_id=account_id,
            owner_name=owner_name,
            initial_deposit=initial_deposit,
            cash_balance=initial_deposit,
        )
        self._accounts[account_id] = account
        self._record_transaction(
            account,
            TransactionType.DEPOSIT,
            None,
            None,
            None,
            initial_deposit,
            notes="initial deposit",
        )
        return account_id

    def deposit(self, account_id: str, amount: float) -> TransactionRecord:
        self._validate_amount(amount)
        account = self._get_account(account_id)
        account.cash_balance += amount
        return self._record_transaction(account, TransactionType.DEPOSIT, None, None, None, amount)

    def withdraw(self, account_id: str, amount: float) -> TransactionRecord:
        self._validate_amount(amount)
        account = self._get_account(account_id)
        if account.cash_balance - amount < 0:
            raise InsufficientFundsError("Withdrawal would create negative cash balance")
        account.cash_balance -= amount
        return self._record_transaction(account, TransactionType.WITHDRAWAL, None, None, None, -amount)

    def buy_shares(self, account_id: str, symbol: str, quantity: int) -> TransactionRecord:
        self._validate_quantity(quantity)
        account = self._get_account(account_id)
        unit_price = self.price_fn(symbol)
        total_cost = unit_price * quantity
        if account.cash_balance < total_cost:
            raise InsufficientFundsError("Insufficient cash to complete purchase")
        account.cash_balance -= total_cost
        account.holdings[symbol.upper()] = account.holdings.get(symbol.upper(), 0) + quantity
        return self._record_transaction(account, TransactionType.BUY, symbol.upper(), quantity, unit_price, -total_cost)

    def sell_shares(self, account_id: str, symbol: str, quantity: int) -> TransactionRecord:
        self._validate_quantity(quantity)
        account = self._get_account(account_id)
        symbol = symbol.upper()
        held = account.holdings.get(symbol, 0)
        if held < quantity:
            raise InsufficientHoldingsError("Insufficient holdings to sell")
        unit_price = self.price_fn(symbol)
        total_proceeds = unit_price * quantity
        account.holdings[symbol] = held - quantity
        if account.holdings[symbol] == 0:
            del account.holdings[symbol]
        account.cash_balance += total_proceeds
        return self._record_transaction(account, TransactionType.SELL, symbol, quantity, unit_price, total_proceeds)

    def get_holdings(self, account_id: str) -> Dict[str, int]:
        return dict(self._get_account(account_id).holdings)

    def get_transaction_history(self, account_id: str) -> List[TransactionRecord]:
        return list(self._get_account(account_id).transactions)

    def get_portfolio_value(self, account_id: str) -> float:
        account = self._get_account(account_id)
        return account.cash_balance + self._calculate_market_value(account.holdings)

    def get_profit_loss(self, account_id: str) -> float:
        account = self._get_account(account_id)
        return self.get_portfolio_value(account_id) - account.initial_deposit

    def get_account_summary(self, account_id: str) -> dict:
        account = self._get_account(account_id)
        return {
            "account_id": account.account_id,
            "owner_name": account.owner_name,
            "cash_balance": account.cash_balance,
            "initial_deposit": account.initial_deposit,
            "portfolio_value": self.get_portfolio_value(account_id),
            "profit_loss": self.get_profit_loss(account_id),
            "holdings": dict(account.holdings),
            "transaction_count": len(account.transactions),
        }

    def list_accounts(self) -> List[dict]:
        return [
            {
                "account_id": account.account_id,
                "owner_name": account.owner_name,
                "cash_balance": account.cash_balance,
            }
            for account in self._accounts.values()
        ]
