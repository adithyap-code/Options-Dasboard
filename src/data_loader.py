"""Fetch option chains from yfinance, or load a CSV override."""

from __future__ import annotations

import io
import os
from pathlib import Path

import pandas as pd
import yfinance as yf

CACHE_DIR = Path(os.environ.get("CACHE_DIR", "data"))


def _normalize(df: pd.DataFrame, opt_type: str) -> pd.DataFrame:
    out = pd.DataFrame({
        "strike": pd.to_numeric(df.get("strike"), errors="coerce"),
        "type": opt_type,
        "bid": pd.to_numeric(df.get("bid"), errors="coerce"),
        "ask": pd.to_numeric(df.get("ask"), errors="coerce"),
        "last": pd.to_numeric(df.get("lastPrice", df.get("last")), errors="coerce"),
        "iv": pd.to_numeric(df.get("impliedVolatility", df.get("iv")), errors="coerce"),
        "openInterest": pd.to_numeric(df.get("openInterest"), errors="coerce"),
    })
    out = out.dropna(subset=["strike"]).sort_values("strike").reset_index(drop=True)
    return out


def fetch_chain(ticker: str, expiry: str) -> tuple[pd.DataFrame, float]:
    """Fetch the option chain for ticker/expiry from Yahoo Finance.

    Returns (chain_df, spot_price). Caches the combined chain to data/.
    """
    t = yf.Ticker(ticker)
    try:
        chain = t.option_chain(expiry)
    except Exception as exc:
        raise RuntimeError(
            f"Could not fetch chain for {ticker} {expiry}: {exc}"
        ) from exc

    calls = _normalize(chain.calls, "call")
    puts = _normalize(chain.puts, "put")
    combined = pd.concat([calls, puts], ignore_index=True)

    spot = _get_spot(t)

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    combined.to_csv(CACHE_DIR / f"{ticker}_{expiry}.csv", index=False)
    return combined, spot


def _get_spot(t: yf.Ticker) -> float:
    try:
        price = t.fast_info.get("last_price") or t.fast_info.get("lastPrice")
        if price:
            return float(price)
    except Exception:
        pass
    try:
        hist = t.history(period="1d")
        if not hist.empty:
            return float(hist["Close"].iloc[-1])
    except Exception:
        pass
    raise RuntimeError("Could not determine spot price from yfinance")


def load_uploaded_csv(file) -> pd.DataFrame:
    """Load a user-uploaded CSV override.

    Expected columns: strike, type, bid, ask, last (type in {call, put}).
    """
    raw = file.read() if hasattr(file, "read") else Path(file).read_bytes()
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8", errors="replace")
    df = pd.read_csv(io.StringIO(raw))
    required = {"strike", "type"}
    if not required.issubset(df.columns):
        raise ValueError(f"CSV must contain columns {required}, got {list(df.columns)}")
    df["type"] = df["type"].astype(str).str.lower().str.strip()
    df = df[df["type"].isin(["call", "put"])].copy()
    parts = []
    for kind in ("call", "put"):
        sub = df[df["type"] == kind].copy()
        if not sub.empty:
            parts.append(_normalize(sub, kind))
    return pd.concat(parts, ignore_index=True) if parts else _normalize(df, "mixed")


def list_expiries(ticker: str) -> list[str]:
    try:
        return list(yf.Ticker(ticker).options)
    except Exception as exc:
        raise RuntimeError(f"Could not list expiries for {ticker}: {exc}") from exc