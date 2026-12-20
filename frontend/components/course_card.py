"""Reusable course card component with category-themed gradient banners."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st

from frontend.styles.theme import category_visual, level_label_tr, status_label_tr


def render_course_card(
    course: dict[str, Any],
    *,
    progress_percent: float | None = None,
    action_label: str | None = None,
    action_key: str | None = None,
    disabled: bool = False,
) -> bool:
    """Render a styled course card and return True if the action button was clicked."""
    raw_category = course.get("category", "Genel")
    gradient, emoji = category_visual(raw_category)
    title = html.escape(course.get("title", "Kurs"))
    category = html.escape(raw_category)
    level = html.escape(level_label_tr(course.get("level", "beginner")))
    instructor = html.escape(course.get("instructor_name", "Eğitmen"))
    lesson_count = course.get("lesson_count", 0)
    status = course.get("status", "published")
    desc = course.get("description", "") or ""
    short_desc = html.escape(desc[:115] + ("..." if len(desc) > 115 else ""))

    status_badge = (
        f'<span class="lms-badge lms-badge-{html.escape(status)}">'
        f"{html.escape(status_label_tr(status))}</span>"
    )

    st.markdown(
        f"""
        <div class="lms-card">
            <div class="lms-course-banner" style="background:{gradient};">
                <div style="display:flex; justify-content:space-between; align-items:center;">
                    <span style="font-size:1.35rem;">{emoji}</span>
                    <span style="background:rgba(255,255,255,0.22); padding:0.18rem 0.55rem; border-radius:999px; font-size:0.72rem;">{level}</span>
                </div>
                <div>{category}</div>
            </div>
            <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:0.45rem;">
                <div class="lms-course-title">{title}</div>
                {status_badge}
            </div>
            <div class="lms-muted" style="margin:0.35rem 0 0.65rem 0; min-height:2.4rem;">{short_desc or 'Açıklama bulunmuyor.'}</div>
            <div class="lms-muted" style="border-top:1px solid #F1F5F9; padding-top:0.5rem; font-weight:500;">
                👤 {instructor} &nbsp;·&nbsp; 📚 {lesson_count} ders
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if progress_percent is not None:
        clamped = max(0.0, min(100.0, float(progress_percent)))
        st.progress(clamped / 100.0, text=f"İlerleme: %{clamped:.0f}")

    if action_label:
        return st.button(
            action_label,
            key=action_key or f"course_action_{course.get('id')}",
            use_container_width=True,
            disabled=disabled,
            type="primary" if (not disabled and "Kaydol" in action_label) else "secondary",
        )
    return False
