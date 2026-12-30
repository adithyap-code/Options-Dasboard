"""Plotly figure builders for payoff diagrams."""

from __future__ import annotations

import numpy as np
import plotly.graph_objects as go

from .payoff import Combination, breakevens, combination_payoff


def payoff_figure(
    combo: Combination,
    S: np.ndarray,
    stock_entry: float = 0.0,
    height: int = 320,
) -> go.Figure:
    """Build a single payoff diagram for one combination."""
    S = np.asarray(S, dtype=float)
    pnl = combination_payoff(combo, S, stock_entry=stock_entry)
    bes = breakevens(combo, S, stock_entry=stock_entry)

    fig = go.Figure()

    fig.add_hline(y=0, line_width=1, line_color="#999", line_dash="dash")

    fig.add_trace(go.Scatter(
        x=S, y=pnl,
        mode="lines",
        name="Payoff",
        line=dict(color="#4d6bfe", width=2.5),
        fill="tozeroy",
        fillcolor="rgba(77,107,254,0.08)",
        hovertemplate="Spot %{x:.2f}<br>P/L %{y:.2f}<extra></extra>",
    ))

    for be in bes:
        fig.add_vline(x=be, line_width=1, line_dash="dot", line_color="#c0392b")

    fig.add_vline(
        x=stock_entry,
        line_width=1.5,
        line_dash="dash",
        line_color="#27ae60",
    )

    fig.update_layout(
        title=dict(text=combo.name, font=dict(size=13)),
        margin=dict(l=40, r=20, t=40, b=40),
        height=height,
        showlegend=False,
        xaxis_title="Spot at expiry",
        yaxis_title="P/L",
        hovermode="x unified",
        template="plotly_white",
    )
    return fig


def leg_summary(combo: Combination) -> str:
    """Human-readable leg breakdown for captions."""
    if not combo.legs:
        return ""
    parts = [leg.label() for leg in combo.legs]
    desc = f" — {combo.description}" if combo.description else ""
    return " + ".join(parts) + desc