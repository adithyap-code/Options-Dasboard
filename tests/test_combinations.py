"""Tests for combination generation logic."""

from src.payoff import Combination, Leg, generate_combinations


def test_generates_straddle_for_mixed_types():
    a = Leg("call", "long", strike=100, premium=5)
    b = Leg("put", "long", strike=95, premium=3)
    combos = generate_combinations(a, b, include_stock=False)
    names = [c.name for c in combos]
    assert any("straddle" in n.lower() or "strangle" in n.lower() for n in names)


def test_generates_verticals_for_same_type():
    a = Leg("call", "long", strike=100, premium=5)
    b = Leg("call", "long", strike=110, premium=2)
    combos = generate_combinations(a, b, include_stock=False)
    names = [c.name for c in combos]
    assert any("vertical" in n.lower() for n in names)


def test_stock_overlays_included():
    a = Leg("call", "long", strike=100, premium=5)
    b = Leg("put", "long", strike=95, premium=3)
    combos = generate_combinations(a, b, include_stock=True, stock_entry=100)
    names = [c.name.lower() for c in combos]
    assert any("covered call" in n for n in names)
    assert any("protective put" in n for n in names)
    assert any("collar" in n for n in names)


def test_combination_premium_sign():
    combo = Combination("test", (
        Leg("call", "long", strike=100, premium=5),
        Leg("call", "short", strike=110, premium=2),
    ))
    # net debit: 5 - 2 = 3
    assert abs(combo.total_premium() - 3) < 1e-9