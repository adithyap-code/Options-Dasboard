"""Small helpers: date parsing, ticker validation, premium resolution."""

from __future__ import annotations

import datetime as dt

import pandas as pd


def parse_expiry(date_str: str) -> str:
    """Validate a YYYY-MM-DD expiry string and return it normalized."""
    try:
        d = dt.date.fromisoformat(date_str.strip())
    except ValueError as exc:
        raise ValueError(f"Expiry must be YYYY-MM-DD, got {date_str!r}") from exc
    return d.isoformat()


def normalize_ticker(ticker: str) -> str:
    t = ticker.strip().upper()
    if not t:
        raise ValueError("Ticker cannot be empty")
    return t


def resolve_premium(row: pd.Series) -> float:
    """Pick a usable premium from a chain row.

    Prefer the bid/ask midpoint when both sides are present, else last.
    """
    bid = row.get("bid")
    ask = row.get("ask")
    last = row.get("last")
    if pd.notna(bid) and pd.notna(ask) and bid > 0 and ask > 0:
        return float((bid + ask) / 2.0)
    if pd.notna(last) and last > 0:
        return float(last)
    if pd.notna(bid) and bid > 0:
        return float(bid)
    if pd.notna(ask) and ask > 0:
        return float(ask)
    raise ValueError(f"No usable premium for row: {row.to_dict()}")


def nearest_strike(strikes: list[float], target: float) -> float:
    """Return the strike closest to target."""
    if not strikes:
        raise ValueError("No strikes available")
    return min(strikes, key=lambda s: abs(s - target))


def spot_range(spot: float, width: float = 0.5, points: int = 400) -> list[float]:
    """Generate a spot-price grid from (1-width)*spot to (1+width)*spot."""
    lo = max(0.01, spot * (1.0 - width))
    hi = spot * (1.0 + width)
    return [lo + (hi - lo) * i / (points - 1) for i in range(points)]