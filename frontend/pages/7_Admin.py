"""Admin panel: user role management, course oversight, system & AI usage analytics."""

from __future__ import annotations

import streamlit as st

from frontend.components.navbar import render_page_header
from frontend.components.progress_card import render_kpi_card
from frontend.services.api_client import (
    APIClientError,
    cached_ai_usage,
    cached_health,
    cached_list_courses,
    cached_list_users,
    clear_api_cache,
    get_session_client,
    handle_api_error,
)
from frontend.styles.charts import style_plotly_fig
from frontend.styles.theme import role_label_tr, status_label_tr


def render() -> None:
    user = st.session_state.get("user") or {}
    if user.get("role") != "admin":
        st.error("Bu sayfaya yalnızca Yönetici (Admin) rolü erişebilir.")
        return

    render_page_header(
        "Yönetici Paneli",
        "Kullanıcı rolleri, kurs denetimi, sistem sağlığı ve AI kullanım izleme",
        icon="🛡️",
    )
    client = get_session_client()

    tab_users, tab_courses, tab_ai = st.tabs(
        ["👥 Kullanıcı Yönetimi", "📚 Kurs Denetimi", "🤖 AI ve Sistem İzleme"]
    )

    with tab_users:
        try:
            users = cached_list_users()
        except APIClientError as exc:
            handle_api_error(exc)
            return

        if not users:
            st.info("Kullanıcı bulunamadı.")
        else:
            import pandas as pd

            df_users = pd.DataFrame(users)[["id", "full_name", "email", "role", "is_active"]]
            st.dataframe(df_users, use_container_width=True, hide_index=True)

            st.markdown("#### Kullanıcı Rol / Durum Güncelle")
            user_map = {u["id"]: f"{u['full_name']} ({u['email']})" for u in users}
            sel_uid = st.selectbox("Kullanıcı", options=list(user_map.keys()), format_func=lambda k: user_map[k])
            sel_user = next(u for u in users if u["id"] == sel_uid)

            c1, c2 = st.columns(2)
            with c1:
                new_role = st.selectbox(
                    "Rol",
                    ["student", "instructor", "admin"],
                    index=["student", "instructor", "admin"].index(sel_user["role"]),
                    format_func=role_label_tr,
                )
            with c2:
                new_active = st.checkbox("Aktif hesap", value=sel_user["is_active"])

            if st.button("💾 Değişiklikleri Kaydet", type="primary"):
                try:
                    client.update_user_admin(sel_uid, role=new_role, is_active=new_active)
                    clear_api_cache()
                    st.success("Kullanıcı bilgileri güncellendi.")
                    st.rerun()
                except APIClientError as exc:
                    handle_api_error(exc)

    with tab_courses:
        try:
            all_courses = cached_list_courses()
        except APIClientError as exc:
            handle_api_error(exc)
            return

        if not all_courses:
            st.info("Platformda henüz kurs yok.")
        else:
            import pandas as pd

            df_courses = pd.DataFrame(all_courses)[
                ["id", "title", "category", "level", "instructor_name", "status", "lesson_count"]
            ]
            st.dataframe(df_courses, use_container_width=True, hide_index=True)

            c_map = {c["id"]: f"{c['title']} ({status_label_tr(c['status'])})" for c in all_courses}
            sel_cid = st.selectbox("Kurs seç", options=list(c_map.keys()), format_func=lambda k: c_map[k])
            new_status = st.selectbox(
                "Yeni durum", ["draft", "published", "archived"], format_func=status_label_tr
            )
            if st.button("Durumu Güncelle"):
                try:
                    client.update_course(sel_cid, {"status": new_status})
                    clear_api_cache()
                    st.success("Kurs durumu güncellendi.")
                    st.rerun()
                except APIClientError as exc:
                    handle_api_error(exc)

    with tab_ai:
        try:
            usage = cached_ai_usage()
            health, latency_ms = cached_health()
        except APIClientError as exc:
            handle_api_error(exc)
            return

        k1, k2, k3, k4 = st.columns(4)
        with k1:
            render_kpi_card(
                "API Yanıt Süresi",
                f"{latency_ms:.0f} ms",
                f"DB: {health.get('database', 'unknown')}",
                icon="⚡",
                accent="emerald",
            )
        with k2:
            render_kpi_card("Toplam AI İsteği", usage["total_requests"], icon="🤖", accent="primary")
        with k3:
            render_kpi_card(
                "Başarılı / Hatalı",
                f"{usage['success_count']} / {usage['error_count']}",
                icon="✅",
                accent="teal",
            )
        with k4:
            render_kpi_card(
                "Toplam Token",
                usage["total_input_tokens"] + usage["total_output_tokens"],
                f"Giriş: {usage['total_input_tokens']}",
                icon="🔢",
                accent="indigo",
            )

        import pandas as pd
        import plotly.express as px

        col1, col2 = st.columns(2, gap="large")
        with col1:
            if usage.get("by_feature"):
                df_f = pd.DataFrame([{"Özellik": k, "Sayı": v} for k, v in usage["by_feature"].items()])
                fig = px.bar(df_f, x="Özellik", y="Sayı", color="Özellik")
                style_plotly_fig(fig, height=300, title="Özelliğe Göre AI Kullanımı")
                st.plotly_chart(fig, use_container_width=True)
        with col2:
            if usage.get("by_provider"):
                df_p = pd.DataFrame([{"Sağlayıcı": k, "Sayı": v} for k, v in usage["by_provider"].items()])
                fig = px.pie(df_p, names="Sağlayıcı", values="Sayı", hole=0.5)
                style_plotly_fig(fig, height=300, title="Sağlayıcı Dağılımı")
                st.plotly_chart(fig, use_container_width=True)

        if usage.get("recent_logs"):
            st.markdown("#### Son AI İşlem Kayıtları (İçerik Saklanmaz)")
            st.dataframe(pd.DataFrame(usage["recent_logs"]), use_container_width=True, hide_index=True)
        else:
            st.info("Henüz AI kullanım kaydı bulunmuyor.")


render()
