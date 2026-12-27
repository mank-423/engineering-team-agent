from __future__ import annotations

from typing import Dict


_TEST_PRICES: Dict[str, float] = {
    "AAPL": 190.0,
    "TSLA": 250.0,
    "GOOGL": 140.0,
}


def get_test_share_price(symbol: str) -> float:
    try:
        return _TEST_PRICES[symbol.upper()]
    except KeyError as exc:
        raise ValueError(f"Unknown symbol: {symbol}") from exc


def get_share_price(symbol: str) -> float:
    return get_test_share_price(symbol)
