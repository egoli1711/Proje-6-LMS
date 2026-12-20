"""Quizzes page: take course quizzes and inspect attempt history (cached + styled charts)."""

from __future__ import annotations

import streamlit as st

from frontend.components.navbar import render_page_header
from frontend.components.quiz_component import render_quiz_form, render_quiz_result
from frontend.services.api_client import (
    APIClientError,
    cached_my_enrollments,
    cached_my_quiz_attempts,
    clear_api_cache,
    get_session_client,
    handle_api_error,
)
from frontend.styles.charts import style_plotly_fig


def render() -> None:
    render_page_header(
        "Quizler ve Sonuçlar",
        "Bilginizi test edin, detaylı analiz ve geçmiş sonuçlarınızı görün.",
        icon="📝",
    )
    client = get_session_client()

    tab_take, tab_history = st.tabs(["📝 Quiz Çöz", "📊 Geçmiş Sonuçlarım"])

    with tab_take:
        try:
            enrollments = cached_my_enrollments()
        except APIClientError as exc:
            handle_api_error(exc)
            return

        if not enrollments:
            st.info("Quiz çözmek için önce bir kursa kayıt olmalısınız.")
        else:
            course_opts = {e["course_id"]: e["course_title"] for e in enrollments}
            selected_cid = st.selectbox(
                "Kurs seçin",
                options=list(course_opts.keys()),
                format_func=lambda cid: course_opts[cid],
            )
            try:
                quizzes = client.list_course_quizzes(selected_cid)
            except APIClientError as exc:
                handle_api_error(exc)
                return

            if not quizzes:
                st.info("Bu kursa ait henüz quiz eklenmemiş.")
            else:
                q_opts = {
                    q["id"]: f"{q['title']} ({q['question_count']} soru{' · AI' if q['is_ai_generated'] else ''})"
                    for q in quizzes
                }
                selected_qid = st.selectbox(
                    "Quiz seçin",
                    options=list(q_opts.keys()),
                    format_func=lambda qid: q_opts[qid],
                )
                try:
                    quiz_detail = client.get_quiz(selected_qid)
                except APIClientError as exc:
                    handle_api_error(exc)
                    return

                answers = render_quiz_form(quiz_detail)
                if answers is not None:
                    with st.spinner("Cevaplarınız değerlendiriliyor..."):
                        try:
                            result = client.submit_quiz(selected_qid, answers)
                            clear_api_cache()
                            st.session_state["last_quiz_result"] = result
                        except APIClientError as exc:
                            handle_api_error(exc)

                last_res = st.session_state.get("last_quiz_result")
                if last_res and last_res.get("quiz_id") == selected_qid:
                    st.divider()
                    st.markdown("### Son Değerlendirme")
                    render_quiz_result(last_res)

    with tab_history:
        try:
            attempts = cached_my_quiz_attempts()
        except APIClientError as exc:
            handle_api_error(exc)
            return

        if not attempts:
            st.info("Henüz tamamladığınız bir quiz bulunmuyor.")
            return

        import pandas as pd
        import plotly.express as px

        rows = [
            {
                "Quiz": a["quiz_title"],
                "Kurs": a["course_title"],
                "Puan": f"{a['score']}/{a['max_score']}",
                "Başarı (%)": a["percentage"],
                "Tarih": a["completed_at"][:19].replace("T", " "),
            }
            for a in attempts
        ]
        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True, hide_index=True)

        fig = px.bar(
            df,
            x="Quiz",
            y="Başarı (%)",
            color="Kurs",
            range_y=[0, 100],
        )
        style_plotly_fig(fig, height=320, title="Quiz Başarı Grafiği (%)")
        st.plotly_chart(fig, use_container_width=True)


render()
