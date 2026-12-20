"""Student enrolled courses, lesson viewer, completion tracking, and quick AI actions."""

from __future__ import annotations

import streamlit as st

from frontend.components.navbar import render_page_header
from frontend.components.progress_card import render_progress_bar
from frontend.services.api_client import (
    APIClientError,
    cached_course_lessons,
    cached_course_progress,
    cached_my_enrollments,
    clear_api_cache,
    get_session_client,
    handle_api_error,
)


def render() -> None:
    render_page_header(
        "Öğrenim Alanım",
        "Kayıtlı kurslarınızı takip edin, dersleri tamamlayın ve AI desteği alın.",
        icon="🎓",
    )
    client = get_session_client()

    try:
        enrollments = cached_my_enrollments()
    except APIClientError as exc:
        handle_api_error(exc)
        return

    if not enrollments:
        st.info("Henüz kayıtlı olduğunuz bir kurs yok. 'Kurslar' sayfasından kayıt olabilirsiniz.")
        return

    options = {e["course_id"]: f"{e['course_title']} (%{e['progress_percent']:.0f})" for e in enrollments}
    selected_course_id = st.selectbox(
        "Kurs seçin",
        options=list(options.keys()),
        format_func=lambda cid: options[cid],
    )

    try:
        lessons = cached_course_lessons(selected_course_id)
        progress = cached_course_progress(selected_course_id)
    except APIClientError as exc:
        handle_api_error(exc)
        return

    render_progress_bar(
        progress["course_title"],
        progress["progress_percent"],
        f"({progress['completed_lessons']}/{progress['total_lessons']} ders tamamlandı)",
    )
    st.divider()

    if not lessons:
        st.info("Bu kursta henüz yayınlanmış ders bulunmuyor.")
        return

    completed_ids = set(progress.get("completed_lesson_ids", []))
    lesson_col, content_col = st.columns([1, 2.6], gap="large")

    lesson_ids = [lesson["id"] for lesson in lessons]
    default_idx = 0
    if st.session_state.get("active_lesson_id") in lesson_ids:
        default_idx = lesson_ids.index(st.session_state["active_lesson_id"])

    with lesson_col:
        st.markdown("#### 📖 Ders Listesi")
        chosen_id = st.radio(
            "Ders seç",
            options=lesson_ids,
            index=default_idx,
            format_func=lambda lid: next(
                (
                    f"{'✅' if l['id'] in completed_ids else '⬜'} {l['position']}. {l['title']}"
                    for l in lessons
                    if l["id"] == lid
                ),
                str(lid),
            ),
            label_visibility="collapsed",
        )
        st.session_state["active_lesson_id"] = chosen_id

    active_idx = lesson_ids.index(chosen_id)
    active_lesson = lessons[active_idx]
    is_done = active_lesson["id"] in completed_ids

    with content_col:
        st.subheader(f"{active_lesson['position']}. {active_lesson['title']}")
        if is_done:
            st.success("Bu dersi tamamladınız.")

        with st.container(border=True):
            st.markdown(active_lesson.get("content") or "_Bu ders için henüz metin içeriği eklenmemiş._")

        link_cols = st.columns(2)
        if active_lesson.get("video_url"):
            with link_cols[0]:
                st.link_button("🎥 Video Bağlantısı", active_lesson["video_url"], use_container_width=True)
        if active_lesson.get("document_url"):
            with link_cols[1]:
                st.link_button("📄 Doküman Bağlantısı", active_lesson["document_url"], use_container_width=True)

        st.divider()
        b1, b2, b3, b4 = st.columns(4)
        with b1:
            if st.button(
                "🤖 AI ile Özetle",
                use_container_width=True,
                key=f"summarize_{active_lesson['id']}",
            ):
                with st.spinner("Ders özeti oluşturuluyor..."):
                    try:
                        summary = client.ai_summarize(
                            lesson_id=active_lesson["id"], length="medium", level="beginner"
                        )
                        clear_api_cache()
                        st.session_state[f"lesson_summary_{active_lesson['id']}"] = summary
                    except APIClientError as exc:
                        handle_api_error(exc)
        with b2:
            if st.button("💬 AI Asistana Sor", use_container_width=True):
                st.session_state["ai_context_lesson_id"] = active_lesson["id"]
                st.session_state["ai_context_lesson_title"] = active_lesson["title"]
                st.info("Ders bağlamı AI Asistan'a aktarıldı. Sol menüden 'AI Asistan' sayfasını açabilirsiniz.")
        with b3:
            if st.button(
                "✅ Dersi Tamamla",
                type="primary",
                disabled=is_done,
                use_container_width=True,
            ):
                try:
                    client.complete_lesson(active_lesson["id"])
                    clear_api_cache()
                    st.success("Tebrikler! Ders tamamlandı olarak işaretlendi.")
                    st.rerun()
                except APIClientError as exc:
                    handle_api_error(exc)
        with b4:
            if active_idx + 1 < len(lessons):
                if st.button("➡️ Sonraki Ders", use_container_width=True):
                    st.session_state["active_lesson_id"] = lessons[active_idx + 1]["id"]
                    st.rerun()

        cached_summary = st.session_state.get(f"lesson_summary_{active_lesson['id']}")
        if cached_summary:
            with st.container(border=True):
                st.markdown("#### ✨ AI Ders Özeti")
                st.write(cached_summary.get("summary", ""))
                if cached_summary.get("key_concepts"):
                    st.markdown("**Anahtar Kavramlar:** " + ", ".join(cached_summary["key_concepts"]))
                if cached_summary.get("important_notes"):
                    st.markdown("**Önemli Noktalar:**")
                    for note in cached_summary["important_notes"]:
                        st.markdown(f"- {note}")
                if cached_summary.get("learning_outcomes"):
                    st.markdown("**Öğrenme Kazanımları:**")
                    for out in cached_summary["learning_outcomes"]:
                        st.markdown(f"- {out}")
                st.caption(
                    f"Sağlayıcı: {cached_summary.get('provider')} ({cached_summary.get('model_name')}) · "
                    "Özet, orijinal ders içeriğinin yerine geçmez."
                )


render()
