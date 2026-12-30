"""Offline tests for the data loader (uses the fake_yfinance fixture)."""

import io

import pandas as pd

from src.data_loader import fetch_chain, load_uploaded_csv


def test_fetch_chain_normalizes(fake_yfinance):
    df, spot = fetch_chain("AAPL", "2027-01-15")
    assert spot == 150.0
    assert set(["strike", "type", "bid", "ask", "last"]).issubset(df.columns)
    assert set(df["type"]) == {"call", "put"}
    for kind in ("call", "put"):
        strikes = df.loc[df["type"] == kind, "strike"].tolist()
        assert strikes == sorted(strikes), f"{kind} strikes not sorted: {strikes}"
    assert len(df) == 6  # 3 calls + 3 puts
    # cleanup cache file written by fetch_chain
    import pathlib
    p = pathlib.Path("data/AAPL_2027-01-15.csv")
    if p.exists():
        p.unlink()


def test_load_uploaded_csv():
    csv = "strike,type,bid,ask,last\n100,call,4.0,4.2,4.1\n100,PUT,2.0,2.2,2.1\n100,bogus,1,1,1\n"
    df = load_uploaded_csv(io.StringIO(csv))
    assert set(df["type"]) == {"call", "put"}
    assert len(df) == 2  # bogus row dropped
    assert df["last"].notna().all()
    assert all(t.islower() for t in df["type"])