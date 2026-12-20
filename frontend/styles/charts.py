"""Consistent, lightweight Plotly styling matching the LMS SaaS theme."""

from __future__ import annotations

from typing import Any

CHART_PALETTE = ["#2563EB", "#14B8A6", "#6366F1", "#F59E0B", "#10B981", "#0EA5E9"]


def style_plotly_fig(fig: Any, *, height: int = 310, title: str | None = None) -> Any:
    """Apply clean SaaS visual styling to any Plotly figure."""
    layout_kwargs: dict[str, Any] = {
        "height": height,
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "rgba(0,0,0,0)",
        "colorway": CHART_PALETTE,
        "font": {"family": "Plus Jakarta Sans, Segoe UI, sans-serif", "color": "#0F172A", "size": 12},
        "margin": {"t": 44, "b": 28, "l": 16, "r": 16},
        "hoverlabel": {"bgcolor": "#0F172A", "font_color": "#FFFFFF", "bordercolor": "#0F172A"},
        "xaxis": {"showgrid": False, "linecolor": "#CBD5E1"},
        "yaxis": {"showgrid": True, "gridcolor": "#E2E8F0", "gridwidth": 1, "zeroline": False},
        "legend": {"orientation": "h", "yanchor": "bottom", "y": -0.25, "xanchor": "center", "x": 0.5},
    }
    if title is not None:
        layout_kwargs["title"] = {"text": title, "font": {"size": 14, "color": "#0F172A"}}
    fig.update_layout(**layout_kwargs)
    return fig
