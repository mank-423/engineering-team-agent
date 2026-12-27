from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional


class TransactionType:
    DEPOSIT = "deposit"
    WITHDRAWAL = "withdrawal"
    BUY = "buy"
    SELL = "sell"


@dataclass(frozen=True)
class TransactionRecord:
    transaction_id: int
    account_id: str
    transaction_type: str
    symbol: Optional[str]
    quantity: Optional[int]
    unit_price: Optional[float]
    cash_delta: float
    timestamp: str
    notes: Optional[str] = None


@dataclass
class Account:
    account_id: str
    owner_name: str
    initial_deposit: float
    cash_balance: float
    holdings: Dict[str, int] = field(default_factory=dict)
    transactions: List[TransactionRecord] = field(default_factory=list)
