# Options Payoff Dashboard

Enter a ticker, an expiry date, and two option legs (strike + type). The app fetches the chain from Yahoo Finance (or accepts a CSV override) and renders **every meaningful combination** — long/short each leg, plus stock overlays (covered call, protective put, collar, straddle, strangle, verticals) — as separate interactive payoff windows, all visible at once.

Expiry-only payoff (hockey-stick diagrams), no mid-life time-decay curves.

## Setup

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Usage

1. Type a ticker (e.g. `AAPL`) and an expiry date (`YYYY-MM-DD`, must be in `Ticker.options`).
2. Pick two strikes from the fetched chain and choose call/put for each.
3. Toggle which combinations to display, optionally include a stock leg.
4. All payoff graphs appear in a responsive grid. Each is interactive (hover, zoom).

## CSV override

If Yahoo is rate-limited or you want broker quotes, upload a CSV with columns:

```
strike,type,bid,ask,last
180,call,4.20,4.35,4.28
175,put,2.10,2.25,2.18
```

`type` is `call` or `put`. The upload replaces the fetched chain for that session.

## Files

- `app.py` — Streamlit UI + grid orchestration
- `src/data_loader.py` — yfinance fetch, CSV upload, caching
- `src/payoff.py` — leg math + combination generator
- `src/plots.py` — Plotly figure builders
- `src/utils.py` — date/strike helpers
- `tests/` — pure-math unit tests (run with `pytest`)

## Notes / caveats

- Yahoo quotes can be stale on illiquid strikes; `mid = (bid+ask)/2` is used when both sides exist, else `last`.
- `yfinance` rate-limits aggressive requests; fetched chains are cached under `data/`.
- Payoff is at expiry: `sum(leg_payoff) − total_premium`.

</BDS:create_file>

<BDS:create_file fileName="options-payoff-dashboard/.env.example">

# Optional: cache directory for fetched option chains

CACHE_DIR=data

# Optional: default spot fallback if yfinance fast_info fails

DEFAULT_RISK_FREE_RATE=0.05

</BDS:create_file>

<BDS:create_file fileName="options-payoff-dashboard/src/__init__.py">

```python
"""Options payoff dashboard package."""

