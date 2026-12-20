"""Role-adaptive Dashboard page with cached API reads and styled Plotly charts."""

from __future__ import annotations

import streamlit as st

from frontend.components.navbar import render_page_header
from frontend.components.progress_card import render_kpi_card, render_progress_bar
from frontend.services.api_client import (
    APIClientError,
    cached_admin_analytics,
    cached_instructor_analytics,
    cached_student_analytics,
    handle_api_error,
)
from frontend.styles.charts import style_plotly_fig


def _render_student_dashboard() -> None:
    try:
        data = cached_student_analytics()
    except APIClientError as exc:
        handle_api_error(exc)
        return

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card(
            "Kayıtlı Kurslar", data["enrolled_courses_count"], "Aktif öğrenme", icon="📚", accent="primary"
        )
    with c2:
        render_kpi_card(
            "Tamamlanan Ders", data["completed_lessons_count"], "Toplam ilerleme", icon="✅", accent="teal"
        )
    with c3:
        render_kpi_card(
            "Ort. Quiz Puanı",
            f"%{data['average_quiz_score_percent']:.1f}",
            f"{data['recent_quiz_count']} deneme",
            icon="🏆",
            accent="indigo",
        )
    with c4:
        render_kpi_card(
            "Genel İlerleme",
            f"%{data['overall_progress_percent']:.1f}",
            "Tüm kurslar",
            icon="🚀",
            accent="emerald",
        )

    st.markdown("### 📚 Öğrenmeye Devam Et")
    courses = data.get("courses", [])
    if not courses:
        st.info("Henüz bir kursa kayıtlı değilsiniz. 'Kurslar' sayfasından kurs keşfedebilirsiniz.")
        return

    import pandas as pd
    import plotly.express as px

    col_left, col_right = st.columns([1.25, 1], gap="large")
    with col_left:
        for item in courses:
            with st.container(border=True):
                render_progress_bar(
                    item["course_title"],
                    item["progress_percent"],
                    f"({item['completed_lessons']}/{item['total_lessons']} ders)",
                )
    with col_right:
        df = pd.DataFrame(courses)
        fig = px.bar(
            df,
            x="course_title",
            y="progress_percent",
            color="category",
            labels={"course_title": "Kurs", "progress_percent": "İlerleme (%)"},
            range_y=[0, 100],
        )
        style_plotly_fig(fig, height=300, title="Kurs İlerleme Yüzdesi (%)")
        st.plotly_chart(fig, use_container_width=True)


def _render_instructor_dashboard() -> None:
    try:
        data = cached_instructor_analytics()
    except APIClientError as exc:
        handle_api_error(exc)
        return

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("Toplam Kurs", data["total_courses"], "Oluşturduğunuz", icon="📚", accent="primary")
    with c2:
        render_kpi_card("Yayındaki Kurslar", data["published_courses"], "Öğrencilere açık", icon="🟢", accent="emerald")
    with c3:
        render_kpi_card("Toplam Öğrenci", data["total_enrollments"], "Tüm kurslarınız", icon="👥", accent="teal")
    with c4:
        render_kpi_card("Oluşturulan Quiz", data["total_quizzes"], "Değerlendirmeler", icon="📝", accent="indigo")

    courses = data.get("courses", [])
    if not courses:
        st.info("Henüz kurs oluşturmadınız. 'Eğitmen Stüdyosu'ndan ilk kursunuzu ekleyin.")
        return

    import pandas as pd
    import plotly.express as px

    st.markdown("### 📊 Kurs Performans Özeti")
    df = pd.DataFrame(courses)
    col_tbl, col_chart = st.columns([1.2, 1], gap="large")
    with col_tbl:
        st.dataframe(
            df.rename(
                columns={
                    "title": "Kurs",
                    "status": "Durum",
                    "lesson_count": "Ders",
                    "enrollment_count": "Kayıtlı Öğrenci",
                    "avg_progress_percent": "Ort. İlerleme (%)",
                }
            )[["Kurs", "Durum", "Ders", "Kayıtlı Öğrenci", "Ort. İlerleme (%)"]],
            use_container_width=True,
            hide_index=True,
        )
    with col_chart:
        fig = px.bar(
            df,
            x="title",
            y="enrollment_count",
            color="status",
            labels={"title": "Kurs", "enrollment_count": "Öğrenci"},
        )
        style_plotly_fig(fig, height=300, title="Kurs Bazlı Öğrenci Kayıtları")
        st.plotly_chart(fig, use_container_width=True)


def _render_admin_dashboard() -> None:
    try:
        data = cached_admin_analytics()
    except APIClientError as exc:
        handle_api_error(exc)
        return

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card(
            "Toplam Kullanıcı", data["total_users"], f"{data['active_users']} aktif", icon="👥", accent="primary"
        )
    with c2:
        render_kpi_card("Toplam Kurs", data["total_courses"], "Platform geneli", icon="📚", accent="indigo")
    with c3:
        render_kpi_card(
            "Toplam Kayıt",
            data["total_enrollments"],
            f"{data['total_quiz_attempts']} quiz denemesi",
            icon="🎓",
            accent="teal",
        )
    with c4:
        render_kpi_card("AI İstek Sayısı", data["total_ai_requests"], "Gemini / Groq", icon="🤖", accent="amber")

    import pandas as pd
    import plotly.express as px

    col1, col2 = st.columns(2, gap="large")
    with col1:
        roles = data.get("users_by_role", {})
        if roles:
            df_roles = pd.DataFrame([{"Rol": k, "Sayı": v} for k, v in roles.items()])
            fig = px.pie(df_roles, names="Rol", values="Sayı", hole=0.5)
            style_plotly_fig(fig, height=310, title="Kullanıcı Rol Dağılımı")
            st.plotly_chart(fig, use_container_width=True)
    with col2:
        features = data.get("ai_by_feature", {})
        if features:
            df_ai = pd.DataFrame([{"Özellik": k, "İstek": v} for k, v in features.items()])
            fig = px.bar(df_ai, x="Özellik", y="İstek", color="Özellik")
            style_plotly_fig(fig, height=310, title="AI Özellik Kullanımı")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Henüz AI kullanım kaydı bulunmuyor.")


def render() -> None:
    user = st.session_state.get("user") or {}
    name = user.get("full_name", "")
    render_page_header(f"Hoş Geldiniz, {name}", "Kişisel özetiniz ve platform metrikleri", icon="📊")

    role = user.get("role", "student")
    if role == "admin":
        _render_admin_dashboard()
    elif role == "instructor":
        _render_instructor_dashboard()
    else:
        _render_student_dashboard()


render()
