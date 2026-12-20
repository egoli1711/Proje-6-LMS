"""Reusable interactive quiz taking and result breakdown component."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st


def render_quiz_form(quiz: dict[str, Any]) -> dict[str, int] | None:
    """Render MCQ questions inside a Streamlit form; return answers dict on submit."""
    st.markdown(
        f"""
        <div class="lms-card" style="padding:0.95rem 1.2rem;">
            <div style="font-size:1.15rem; font-weight:700; color:#0F172A;">📝 {html.escape(quiz.get('title', 'Quiz'))}</div>
            <div class="lms-muted">Toplam {len(quiz.get('questions', []))} soru · Kurs: {html.escape(quiz.get('course_title', ''))}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    questions = quiz.get("questions", [])
    if not questions:
        st.info("Bu quizde henüz soru bulunmuyor.")
        return None

    with st.form(key=f"quiz_form_{quiz['id']}"):
        selections: dict[str, int] = {}
        for idx, q in enumerate(questions, start=1):
            st.markdown(f"**{idx}. {q['question_text']}** _({q.get('points', 1)} puan)_")
            options: list[str] = q.get("options", [])
            choice_idx = st.radio(
                f"Soru {idx} seçeneği",
                options=list(range(len(options))),
                format_func=lambda i, opts=options: opts[i],
                key=f"q_{quiz['id']}_{q['id']}",
                label_visibility="collapsed",
            )
            selections[str(q["id"])] = int(choice_idx)
            if idx < len(questions):
                st.divider()

        submitted = st.form_submit_button("✅ Cevapları Gönder", type="primary", use_container_width=True)
        if submitted:
            return selections
    return None


def render_quiz_result(result: dict[str, Any]) -> None:
    """Display styled score banner and per-question explanations."""
    pct = float(result.get("percentage", 0.0))
    if pct >= 70:
        accent, status_text = "#16A34A", "Harika Sonuç!"
    elif pct >= 50:
        accent, status_text = "#F59E0B", "İyi Çaba!"
    else:
        accent, status_text = "#DC2626", "Tekrar Çalışabilirsiniz"

    st.markdown(
        f"""
        <div class="lms-card" style="border-left:5px solid {accent};">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.5rem;">
                <div>
                    <div style="font-size:1.1rem; font-weight:800; color:#0F172A;">{status_text}</div>
                    <div class="lms-muted">Puanınız: {result['score']} / {result['max_score']}</div>
                </div>
                <div style="font-size:2rem; font-weight:800; color:{accent}; font-variant-numeric:tabular-nums;">%{pct:.1f}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.progress(max(0.0, min(1.0, pct / 100.0)))

    for idx, ans in enumerate(result.get("answers", []), start=1):
        icon = "✅" if ans.get("is_correct") else "❌"
        with st.expander(
            f"{icon} Soru {idx}: {ans.get('question_text', '')} ({ans.get('earned_points', 0)}/{ans.get('max_points', 1)} p)"
        ):
            st.markdown(f"**Doğru cevap:** {ans.get('correct_answer_text', '')}")
            if ans.get("explanation"):
                st.info(f"Açıklama: {ans['explanation']}")
            if ans.get("ai_feedback"):
                st.caption(f"AI Geri Bildirimi: {ans['ai_feedback']}")
