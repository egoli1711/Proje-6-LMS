"""Course discovery, search, filtering, and enrollment page (cached reads)."""

from __future__ import annotations

import streamlit as st

from frontend.components.course_card import render_course_card
from frontend.components.navbar import render_page_header
from frontend.services.api_client import (
    APIClientError,
    cached_list_courses,
    cached_my_enrollments,
    clear_api_cache,
    get_session_client,
    handle_api_error,
)


def render() -> None:
    render_page_header(
        "Kurs Kataloğu", "Yeni kursları keşfedin, filtreleyin ve hemen kaydolun.", icon="📚"
    )

    col_search, col_cat, col_lvl = st.columns([2, 1, 1])
    with col_search:
        search = st.text_input("🔍 Kurs ara", placeholder="Python, AI, FastAPI...")
    with col_cat:
        category = st.text_input("🏷️ Kategori", placeholder="Tümü")
    with col_lvl:
        level_map = {
            "Tümü": None,
            "Başlangıç": "beginner",
            "Orta": "intermediate",
            "İleri": "advanced",
        }
        level_label = st.selectbox("🎯 Seviye", options=list(level_map.keys()))

    try:
        courses = cached_list_courses(
            search=search.strip() or None,
            category=category.strip() or None,
            level=level_map[level_label],
        )
        my_enrollments = cached_my_enrollments()
        enrolled_ids = {e["course_id"]: e["progress_percent"] for e in my_enrollments}
    except APIClientError as exc:
        handle_api_error(exc)
        return

    if not courses:
        st.info("Arama kriterlerinize uygun kurs bulunamadı.")
        return

    cols = st.columns(3)
    for idx, course in enumerate(courses):
        cid = course["id"]
        is_enrolled = cid in enrolled_ids
        is_published = course["status"] == "published"
        with cols[idx % 3]:
            label = (
                "✅ Kayıtlısınız"
                if is_enrolled
                else ("🚀 Kursa Kaydol" if is_published else "Yayında Değil")
            )
            clicked = render_course_card(
                course,
                progress_percent=enrolled_ids.get(cid),
                action_label=label,
                action_key=f"enroll_btn_{cid}",
                disabled=is_enrolled or not is_published,
            )
            if clicked and not is_enrolled and is_published:
                try:
                    get_session_client().enroll(cid)
                    clear_api_cache()
                    st.success(f"'{course['title']}' kursuna başarıyla kaydoldunuz!")
                    st.rerun()
                except APIClientError as exc:
                    handle_api_error(exc)


render()
