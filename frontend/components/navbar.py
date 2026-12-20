"""Top hero / navbar banner component."""

from __future__ import annotations

import html

import streamlit as st

from frontend.styles.theme import role_label_tr


def render_page_header(title: str, subtitle: str = "", *, icon: str = "✨") -> None:
    user = st.session_state.get("user") or {}
    role = user.get("role", "student")
    safe_title = html.escape(title)
    safe_sub = html.escape(subtitle)
    safe_icon = html.escape(icon)
    badge = (
        f'<span class="lms-badge lms-badge-hero">{html.escape(role_label_tr(role))}</span>'
        if user
        else ""
    )

    st.markdown(
        f"""
        <div class="lms-hero">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.75rem; position:relative; z-index:1;">
                <div style="display:flex; align-items:center; gap:0.75rem;">
                    <span style="font-size:1.55rem; background:rgba(255,255,255,0.16); padding:0.42rem 0.58rem; border-radius:12px;">{safe_icon}</span>
                    <div>
                        <h1>{safe_title}</h1>
                        {f'<p>{safe_sub}</p>' if subtitle else ''}
                    </div>
                </div>
                {badge}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
