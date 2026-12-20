"""Reusable AI tutor chat interface component."""

from __future__ import annotations

import html

import streamlit as st

from frontend.services.api_client import (
    APIClientError,
    clear_api_cache,
    get_session_client,
    handle_api_error,
)


def render_ai_chat(
    *,
    lesson_id: int | None = None,
    lesson_title: str | None = None,
    level: str = "beginner",
) -> None:
    """Render conversational AI learning assistant tied optionally to a lesson."""
    if "ai_chat_history" not in st.session_state:
        st.session_state["ai_chat_history"] = []

    top_left, top_right = st.columns([4, 1])
    with top_left:
        if lesson_title:
            st.markdown(
                f'<div class="lms-card" style="padding:0.6rem 0.9rem; margin-bottom:0.5rem; border-left:4px solid #2563EB;">📌 <b>Aktif Ders Bağlamı:</b> {html.escape(lesson_title)}</div>',
                unsafe_allow_html=True,
            )
        else:
            st.caption("Genel öğrenme modu aktif. Daha hedefli yanıtlar için yukarıdan bir ders seçebilirsiniz.")
    with top_right:
        if st.button("🧹 Temizle", use_container_width=True, key="clear_ai_chat"):
            st.session_state["ai_chat_history"] = []
            st.rerun()

    for message in st.session_state["ai_chat_history"]:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message.get("meta"):
                st.caption(message["meta"])

    user_prompt = st.chat_input("Dersle veya konuyla ilgili sorunuzu yazın...")
    if user_prompt:
        st.session_state["ai_chat_history"].append({"role": "user", "content": user_prompt})
        with st.chat_message("user"):
            st.markdown(user_prompt)

        with st.chat_message("assistant"):
            with st.spinner("AI yanıt hazırlıyor..."):
                try:
                    resp = get_session_client().ai_tutor(
                        question=user_prompt,
                        lesson_id=lesson_id,
                        level=level,
                    )
                    clear_api_cache()
                    answer = resp.get("answer", "")
                    meta = (
                        f"Sağlayıcı: {resp.get('provider')} ({resp.get('model_name')}) · "
                        f"{resp.get('source_disclaimer', '')}"
                    )
                    st.markdown(answer)
                    st.caption(meta)
                    st.session_state["ai_chat_history"].append(
                        {"role": "assistant", "content": answer, "meta": meta}
                    )
                except APIClientError as exc:
                    handle_api_error(exc)
