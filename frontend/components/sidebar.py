"""Role-aware sidebar component with initials avatar, cached health latency, and logout."""

from __future__ import annotations

import html

import streamlit as st

from frontend.services.api_client import (
    APIClientError,
    cached_health,
    clear_api_cache,
    clear_auth_session,
    get_session_client,
)
from frontend.styles.theme import role_label_tr, user_initials


def render_sidebar() -> None:
    user = st.session_state.get("user")
    with st.sidebar:
        st.markdown(
            """
            <div style="padding:0.2rem 0 0.4rem 0;">
                <div style="font-size:1.22rem; font-weight:800; color:#0F172A; letter-spacing:-0.02em;">🎓 AI-Powered LMS</div>
                <div style="font-size:0.78rem; color:#64748B; font-weight:500;">Akıllı Öğrenme Platformu</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.divider()

        if user:
            role = user.get("role", "student")
            raw_name = user.get("full_name", "Kullanıcı")
            name = html.escape(raw_name)
            email = html.escape(user.get("email", ""))
            initials = html.escape(user_initials(raw_name))
            st.markdown(
                f"""
                <div class="lms-card" style="padding:0.85rem 0.95rem; margin-bottom:0.75rem;">
                    <div style="display:flex; align-items:center; gap:0.7rem;">
                        <div class="lms-avatar">{initials}</div>
                        <div style="min-width:0;">
                            <div style="font-weight:700; color:#0F172A; font-size:0.92rem; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">{name}</div>
                            <div class="lms-muted" style="font-size:0.76rem; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">{email}</div>
                        </div>
                    </div>
                    <div style="margin-top:0.65rem;">
                        <span class="lms-badge lms-badge-{html.escape(role)}">{html.escape(role_label_tr(role))}</span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            col_ref, col_out = st.columns(2)
            with col_ref:
                if st.button("🔄 Yenile", use_container_width=True, key="sidebar_refresh_btn"):
                    clear_api_cache()
                    st.rerun()
            with col_out:
                if st.button("🚪 Çıkış", use_container_width=True, key="sidebar_logout_btn"):
                    try:
                        get_session_client().logout()
                    except APIClientError:
                        pass
                    clear_auth_session()
                    st.rerun()

        st.divider()
        try:
            health, latency_ms = cached_health()
            if health.get("status") == "ok":
                st.markdown(
                    f'<span class="lms-status-pill lms-status-ok">🟢 API Bağlı · {latency_ms:.0f} ms</span>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    '<span class="lms-status-pill lms-status-warn">🟡 API Kısmi</span>',
                    unsafe_allow_html=True,
                )
        except APIClientError:
            st.markdown(
                '<span class="lms-status-pill lms-status-err">🔴 API Bağlantısı Yok</span>',
                unsafe_allow_html=True,
            )
