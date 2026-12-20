"""Reusable KPI metric and progress card components with accent variants."""

from __future__ import annotations

import html

import streamlit as st

_ALLOWED_ACCENTS = {"primary", "teal", "indigo", "emerald", "amber"}


def render_kpi_card(
    label: str,
    value: str | int | float,
    subtext: str = "",
    *,
    icon: str = "📈",
    accent: str = "primary",
) -> None:
    safe_label = html.escape(str(label))
    safe_value = html.escape(str(value))
    safe_sub = html.escape(str(subtext))
    safe_icon = html.escape(icon)
    accent_cls = accent if accent in _ALLOWED_ACCENTS else "primary"

    st.markdown(
        f"""
        <div class="lms-kpi-card lms-kpi-accent-{accent_cls}">
            <div class="lms-kpi-top">
                <div class="lms-kpi-label">{safe_label}</div>
                <span class="lms-kpi-icon">{safe_icon}</span>
            </div>
            <div class="lms-kpi-value">{safe_value}</div>
            {f'<div class="lms-kpi-sub">{safe_sub}</div>' if subtext else ''}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_progress_bar(label: str, percent: float, detail: str = "") -> None:
    clamped = max(0.0, min(100.0, float(percent)))
    st.markdown(f"**{label}** — `{clamped:.0f}%` {detail}")
    st.progress(clamped / 100.0)
