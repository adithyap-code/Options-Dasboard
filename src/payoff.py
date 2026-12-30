"""Option leg math and combination generation (expiry-only payoff)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np

LegKind = Literal["call", "put", "stock"]
Direction = Literal["long", "short"]


@dataclass(frozen=True)
class Leg:
    kind: LegKind
    direction: Direction
    strike: float = 0.0
    premium: float = 0.0

    def label(self) -> str:
        if self.kind == "stock":
            return f"{self.direction.title()} stock"
        return f"{self.direction.title()} {self.kind.title()} {self.strike:g} @ {self.premium:.2f}"


@dataclass(frozen=True)
class Combination:
    name: str
    legs: tuple[Leg, ...]
    description: str = ""

    def total_premium(self) -> float:
        """Net premium paid (positive = debit) across option legs."""
        total = 0.0
        for leg in self.legs:
            if leg.kind == "stock":
                continue
            sign = 1.0 if leg.direction == "long" else -1.0
            total += sign * leg.premium
        return total


def leg_payoff(leg: Leg, S: np.ndarray, stock_entry: float = 0.0) -> np.ndarray:
    """Payoff of a single leg at expiry over spot grid S."""
    S = np.asarray(S, dtype=float)
    if leg.kind == "stock":
        if leg.direction == "long":
            return S - stock_entry
        return stock_entry - S

    if leg.kind == "call":
        intrinsic = np.maximum(S - leg.strike, 0.0)
    else:
        intrinsic = np.maximum(leg.strike - S, 0.0)

    if leg.direction == "long":
        return intrinsic - leg.premium
    return leg.premium - intrinsic


def combination_payoff(
    combo: Combination, S: np.ndarray, stock_entry: float = 0.0
) -> np.ndarray:
    """Sum leg payoffs for a combination at expiry."""
    total = np.zeros_like(np.asarray(S, dtype=float))
    for leg in combo.legs:
        total = total + leg_payoff(leg, S, stock_entry=stock_entry)
    return total


def breakevens(combo: Combination, S: np.ndarray, stock_entry: float = 0.0) -> list[float]:
    """Approximate breakevens by sign changes of the payoff curve."""
    S = np.asarray(S, dtype=float)
    pnl = combination_payoff(combo, S, stock_entry=stock_entry)
    crossings = []
    for i in range(1, len(S)):
        a, b = pnl[i - 1], pnl[i]
        if a == 0:
            crossings.append(float(S[i - 1]))
        elif a * b < 0:
            t = -a / (b - a)
            crossings.append(float(S[i - 1] + t * (S[i] - S[i - 1])))
    return crossings


def generate_combinations(
    opt_a: Leg,
    opt_b: Leg,
    include_stock: bool = True,
    stock_entry: float = 0.0,
) -> list[Combination]:
    """Build the full set of combinations from two chosen option legs."""
    if opt_a.kind not in ("call", "put") or opt_b.kind not in ("call", "put"):
        raise ValueError("Both option legs must be call or put")

    long_a = Leg(opt_a.kind, "long", opt_a.strike, opt_a.premium)
    short_a = Leg(opt_a.kind, "short", opt_a.strike, opt_a.premium)
    long_b = Leg(opt_b.kind, "long", opt_b.strike, opt_b.premium)
    short_b = Leg(opt_b.kind, "short", opt_b.strike, opt_b.premium)

    combos: list[Combination] = []

    combos.append(Combination("Long " + opt_a.kind, (long_a,), "Single long option"))
    combos.append(Combination("Short " + opt_a.kind, (short_a,), "Single short option"))
    combos.append(Combination("Long " + opt_b.kind, (long_b,), "Single long option"))
    combos.append(Combination("Short " + opt_b.kind, (short_b,), "Single short option"))

    both_long = (long_a, long_b)
    both_short = (short_a, short_b)
    a_long_b_short = (long_a, short_b)
    a_short_b_long = (short_a, long_b)

    if opt_a.kind == opt_b.kind:
        if opt_a.kind == "call":
            combos.append(Combination("Call vertical (long lower, short higher)",
                                      a_long_b_short if opt_a.strike <= opt_b.strike else a_short_b_long,
                                      "Debit/credit call vertical"))
            combos.append(Combination("Reverse call vertical",
                                      a_short_b_long if opt_a.strike <= opt_b.strike else a_long_b_short,
                                      "Reverse call vertical"))
        else:
            combos.append(Combination("Put vertical (long higher, short lower)",
                                      a_long_b_short if opt_a.strike >= opt_b.strike else a_short_b_long,
                                      "Debit/credit put vertical"))
            combos.append(Combination("Reverse put vertical",
                                      a_short_b_long if opt_a.strike >= opt_b.strike else a_long_b_short,
                                      "Reverse put vertical"))
    else:
        combos.append(Combination("Long straddle/strangle", both_long,
                                  "Long call + long put"))
        combos.append(Combination("Short straddle/strangle", both_short,
                                  "Short call + short put"))
        combos.append(Combination("Long call + short put (synthetic long)", a_long_b_short,
                                  "Risk reversal"))
        combos.append(Combination("Short call + long put (synthetic short)", a_short_b_long,
                                  "Risk reversal"))

    if include_stock:
        stock_long = Leg("stock", "long", premium=stock_entry)
        stock_short = Leg("stock", "short", premium=stock_entry)

        combos.append(Combination("Covered call (long stock + short call)",
                                  (stock_long, short_a if opt_a.kind == "call" else short_b),
                                  "Long stock, short call"))
        combos.append(Combination("Protective put (long stock + long put)",
                                  (stock_long, long_a if opt_a.kind == "put" else long_b),
                                  "Long stock, long put"))
        combos.append(Combination("Collar (long stock + long put + short call)",
                                  (stock_long,
                                   long_a if opt_a.kind == "put" else long_b,
                                   short_b if opt_a.kind == "put" else short_a),
                                  "Long stock, long put, short call"))
        combos.append(Combination("Short stock + long call (protective call)",
                                  (stock_short, long_a if opt_a.kind == "call" else long_b),
                                  "Short stock, long call"))
        combos.append(Combination("Short stock + short put",
                                  (stock_short, short_a if opt_a.kind == "put" else short_b),
                                  "Short stock, short put"))

    return combos