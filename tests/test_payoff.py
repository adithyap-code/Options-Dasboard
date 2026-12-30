"""Unit tests for payoff math (pure functions, no network)."""

import numpy as np

from src.payoff import (
    Combination,
    Leg,
    breakevens,
    combination_payoff,
    leg_payoff,
)


def test_long_call_payoff():
    leg = Leg("call", "long", strike=100, premium=5)
    S = np.array([80, 100, 110, 120])
    pnl = leg_payoff(leg, S)
    assert np.allclose(pnl, [-5, -5, 5, 15])


def test_short_call_payoff():
    leg = Leg("call", "short", strike=100, premium=5)
    S = np.array([80, 100, 110, 120])
    pnl = leg_payoff(leg, S)
    assert np.allclose(pnl, [5, 5, -5, -15])


def test_long_put_payoff():
    leg = Leg("put", "long", strike=100, premium=4)
    S = np.array([80, 100, 110])
    pnl = leg_payoff(leg, S)
    assert np.allclose(pnl, [16, -4, -4])


def test_stock_leg_payoff():
    long_stock = Leg("stock", "long", premium=100)
    short_stock = Leg("stock", "short", premium=100)
    S = np.array([80, 100, 120])
    assert np.allclose(leg_payoff(long_stock, S, stock_entry=100), [-20, 0, 20])
    assert np.allclose(leg_payoff(short_stock, S, stock_entry=100), [20, 0, -20])


def test_covered_call_payoff():
    combo = Combination("covered call", (
        Leg("stock", "long", premium=100),
        Leg("call", "short", strike=110, premium=3),
    ))
    S = np.array([90, 100, 110, 120])
    pnl = combination_payoff(combo, S, stock_entry=100)
    # at 90: -10 + 3 = -7; at 100: 0 + 3 = 3; at 110: 10 + 3 = 13; at 120: 20 + 3 - 10 = 13
    assert np.allclose(pnl, [-7, 3, 13, 13])


def test_breakevens_long_call():
    combo = Combination("long call", (Leg("call", "long", strike=100, premium=5),))
    S = np.linspace(80, 120, 401)
    bes = breakevens(combo, S)
    assert len(bes) == 1
    assert abs(bes[0] - 105) < 0.5