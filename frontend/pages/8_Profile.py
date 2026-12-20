"""User profile management page with cached read and avatar card."""

from __future__ import annotations

import html

import streamlit as st

from frontend.components.navbar import render_page_header
from frontend.services.api_client import (
    APIClientError,
    cached_my_profile,
    clear_api_cache,
    get_session_client,
    handle_api_error,
)
from frontend.styles.theme import role_label_tr, user_initials


def render() -> None:
    render_page_header("Profilim", "Hesap bilgilerinizi görüntüleyin ve güncelleyin.", icon="👤")
    client = get_session_client()

    try:
        profile = cached_my_profile()
    except APIClientError as exc:
        handle_api_error(exc)
        return

    c1, c2 = st.columns([1.25, 1], gap="large")
    with c1:
        with st.form("update_profile_form"):
            full_name = st.text_input("Ad Soyad", value=profile.get("full_name", ""))
            st.text_input("E-posta", value=profile.get("email", ""), disabled=True)
            st.text_input("Rol", value=role_label_tr(profile.get("role", "student")), disabled=True)
            submitted = st.form_submit_button("💾 Bilgileri Güncelle", type="primary")

        if submitted:
            if len(full_name.strip()) < 2:
                st.warning("Ad soyad en az 2 karakter olmalıdır.")
            else:
                try:
                    updated = client.update_my_profile(full_name.strip())
                    clear_api_cache()
                    st.session_state["user"] = updated
                    st.success("Profiliniz başarıyla güncellendi.")
                    st.rerun()
                except APIClientError as exc:
                    handle_api_error(exc)

    with c2:
        raw_name = profile.get("full_name", "Kullanıcı")
        role = profile.get("role", "student")
        st.markdown(
            f"""
            <div class="lms-card">
                <div style="display:flex; align-items:center; gap:0.85rem; margin-bottom:0.9rem;">
                    <div class="lms-avatar" style="width:52px; height:52px; font-size:1.15rem;">{html.escape(user_initials(raw_name))}</div>
                    <div>
                        <div style="font-size:1.1rem; font-weight:800; color:#0F172A;">{html.escape(raw_name)}</div>
                        <span class="lms-badge lms-badge-{html.escape(role)}">{html.escape(role_label_tr(role))}</span>
                    </div>
                </div>
                <div class="lms-muted"><b>Durum:</b> {'🟢 Aktif' if profile.get('is_active') else '🔴 Pasif'}</div>
                <div class="lms-muted"><b>Kayıt Tarihi:</b> <code>{html.escape(str(profile.get('created_at', ''))[:10])}</code></div>
                <div class="lms-muted"><b>Son Güncelleme:</b> <code>{html.escape(str(profile.get('updated_at', ''))[:10])}</code></div>
            </div>
            """,
            unsafe_allow_html=True,
        )


render()
