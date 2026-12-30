"""Streamlit entry point: options payoff dashboard (expiry-only)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import streamlit as st

sys.path.insert(0, str(Path(__file__).parent))

from src.data_loader import fetch_chain, list_expiries, load_uploaded_csv
from src.payoff import Leg, generate_combinations
from src.plots import leg_summary, payoff_figure
from src.utils import normalize_ticker, parse_expiry, resolve_premium, spot_range

st.set_page_config(page_title="Options Payoff Dashboard", layout="wide")
st.title("Options Payoff Dashboard")
st.caption("Expiry-only payoff diagrams. Enter a ticker, expiry, and two option legs.")

# ---------------------------------------------------------------------------
# Sidebar: inputs
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Inputs")
    ticker = st.text_input("Ticker", value="AAPL")
    expiry = st.text_input("Expiry (YYYY-MM-DD)", value="")

    if st.button("List expiries"):
        try:
            ticker_n = normalize_ticker(ticker)
            exps = list_expiries(ticker_n)
            st.write("Available expiries:")
            st.code("\n".join(exps[:30]))
        except Exception as exc:
            st.error(str(exc))

    st.divider()
    upload = st.file_uploader("Optional CSV override", type="csv",
                              help="Columns: strike,type,bid,ask,last")

    st.divider()
    include_stock = st.checkbox("Include stock overlays", value=True)
    width_pct = st.slider("Spot range width (±%)", 20, 80, 50, step=5) / 100.0
    max_panels = st.slider("Max combinations shown", 4, 30, 12)


# ---------------------------------------------------------------------------
# Load chain
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def _cached_fetch(ticker: str, expiry: str):
    return fetch_chain(ticker, expiry)


def get_chain():
    """Return (chain_df, spot, source_label)."""
    if upload is not None:
        try:
            df = load_uploaded_csv(upload)
            spot_default = float(df["strike"].median())
            spot = st.number_input(
                "Spot price (CSV mode)", value=spot_default, step=0.5, format="%.2f"
            )
            return df, float(spot), "CSV upload"
        except Exception as exc:
            st.error(f"CSV load failed: {exc}")
            return None, None, "error"

    try:
        ticker_n = normalize_ticker(ticker)
        expiry_n = parse_expiry(expiry)
        df, spot = _cached_fetch(ticker_n, expiry_n)
        return df, float(spot), "yfinance"
    except Exception as exc:
        st.error(f"Fetch failed: {exc}")
        return None, None, "error"


chain, spot, source = get_chain()
if chain is None:
    st.stop()

st.success(f"Loaded {len(chain)} strikes from {source}. Spot = {spot:.2f}")

# ---------------------------------------------------------------------------
# Leg selection
# ---------------------------------------------------------------------------
st.subheader("Choose two option legs")

strikes = sorted(chain["strike"].unique().tolist())


def strike_select(label: str, key: str):
    default_idx = min(
        range(len(strikes)), key=lambda i: abs(strikes[i] - spot)
    )
    return st.selectbox(label, strikes, index=default_idx, key=key)


col1, col2 = st.columns(2)
with col1:
    st.markdown("**Leg A**")
    strike_a = strike_select("Strike A", "strike_a")
    type_a = st.radio("Type A", ["call", "put"], horizontal=True, key="type_a")
with col2:
    st.markdown("**Leg B**")
    strike_b = strike_select("Strike B", "strike_b")
    type_b = st.radio("Type B", ["call", "put"], horizontal=True, key="type_b")


def find_premium(strike: float, kind: str) -> float:
    rows = chain[(chain["type"] == kind) & (np.isclose(chain["strike"], strike))]
    if rows.empty:
        st.warning(f"No {kind} quote at strike {strike}; enter premium manually.")
        return float(st.number_input(
            f"Premium for {kind} {strike:g}", value=1.0, step=0.05,
            key=f"prem_{kind}_{strike}"
        ))
    return resolve_premium(rows.iloc[0])


prem_a = find_premium(strike_a, type_a)
prem_b = find_premium(strike_b, type_b)

st.caption(f"Premia resolved: {type_a} {strike_a:g} = {prem_a:.2f}, "
           f"{type_b} {strike_b:g} = {prem_b:.2f}")

# ---------------------------------------------------------------------------
# Generate combinations + plot grid
# ---------------------------------------------------------------------------
opt_a = Leg(type_a, "long", strike_a, prem_a)
opt_b = Leg(type_b, "long", strike_b, prem_b)
combos = generate_combinations(
    opt_a, opt_b, include_stock=include_stock, stock_entry=spot
)
combos = combos[:max_panels]

st.subheader(f"{len(combos)} combinations")
S = np.array(spot_range(spot, width=width_pct))

cols_per_row = 3
rows = [combos[i:i + cols_per_row] for i in range(0, len(combos), cols_per_row)]

for idx, row in enumerate(rows):
    cols = st.columns(cols_per_row)
    for j, (col, combo) in enumerate(zip(cols, row)):
        with col:
            fig = payoff_figure(combo, S, stock_entry=spot)
            st.plotly_chart(fig, use_container_width=True, key=f"payoff_{idx}_{j}")
            st.caption(leg_summary(combo))