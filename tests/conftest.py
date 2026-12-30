"""Shared pytest fixtures: offline yfinance mock."""

import pandas as pd
import pytest
import yfinance as yf


class _FakeChain:
    def __init__(self, calls, puts):
        self.calls = calls
        self.puts = puts


class _FakeFastInfo(dict):
    def __init__(self):
        super().__init__(last_price=150.0, lastPrice=150.0)


class _FakeTicker:
    def __init__(self, ticker):
        self.ticker = ticker
        self.fast_info = _FakeFastInfo()
        self.options = ("2027-01-15", "2027-02-19")

    def option_chain(self, expiry):
        calls = pd.DataFrame({
            "strike": [140, 150, 160],
            "bid": [5.0, 3.0, 1.5],
            "ask": [5.4, 3.2, 1.7],
            "lastPrice": [5.2, 3.1, 1.6],
            "impliedVolatility": [0.2, 0.2, 0.2],
            "openInterest": [100, 200, 150],
        })
        puts = pd.DataFrame({
            "strike": [140, 150, 160],
            "bid": [1.8, 3.5, 6.0],
            "ask": [2.0, 3.8, 6.4],
            "lastPrice": [1.9, 3.6, 6.2],
            "impliedVolatility": [0.2, 0.2, 0.2],
            "openInterest": [80, 220, 90],
        })
        return _FakeChain(calls, puts)

    def history(self, period="1d"):
        return pd.DataFrame({"Close": [149.5]})


@pytest.fixture
def fake_yfinance(monkeypatch):
    monkeypatch.setattr(yf, "Ticker", _FakeTicker)
    return _FakeTicker