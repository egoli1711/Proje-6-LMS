"""AI Learning Assistant, Lesson Summarizer, and Answer Analyzer (cached lesson tree)."""

from __future__ import annotations

import streamlit as st

from frontend.components.ai_chat import render_ai_chat
from frontend.components.navbar import render_page_header
from frontend.services.api_client import (
    APIClientError,
    cached_course_lessons,
    cached_my_enrollments,
    clear_api_cache,
    get_session_client,
    handle_api_error,
)


def _load_accessible_lessons() -> list[dict]:
    lessons: list[dict] = []
    try:
        enrollments = cached_my_enrollments()
        for enrollment in enrollments:
            cid = enrollment["course_id"]
            for lesson in cached_course_lessons(cid):
                lessons.append(
                    {
                        "id": lesson["id"],
                        "label": f"{enrollment['course_title']} — {lesson['position']}. {lesson['title']}",
                        "title": lesson["title"],
                    }
                )
    except APIClientError:
        pass
    return lessons


def render() -> None:
    render_page_header(
        "AI Öğrenme Asistanı",
        "Ders odaklı soru-cevap, akıllı özetleme ve açık uçlu cevap analizi",
        icon="🤖",
    )
    client = get_session_client()
    accessible_lessons = _load_accessible_lessons()

    tab_chat, tab_sum, tab_eval = st.tabs(
        ["💬 AI Asistan (Sohbet)", "📝 Ders Özeti", "🔍 Cevap Analizi"]
    )

    with tab_chat:
        options = {None: "Genel Mod (Ders seçmeden)"}
        for item in accessible_lessons:
            options[item["id"]] = item["label"]

        default_lid = st.session_state.get("ai_context_lesson_id")
        keys = list(options.keys())
        default_idx = keys.index(default_lid) if default_lid in keys else 0

        col_l, col_lvl = st.columns([3, 1])
        with col_l:
            selected_lid = st.selectbox(
                "Ders Bağlamı",
                options=keys,
                index=default_idx,
                format_func=lambda k: options[k],
                key="tutor_lesson_select",
            )
        with col_lvl:
            level = st.selectbox(
                "Seviye",
                options=["beginner", "intermediate", "advanced"],
                format_func=lambda x: {"beginner": "Başlangıç", "intermediate": "Orta", "advanced": "İleri"}[x],
                key="tutor_level_select",
            )

        selected_title = options[selected_lid] if selected_lid is not None else None
        render_ai_chat(lesson_id=selected_lid, lesson_title=selected_title, level=level)

    with tab_sum:
        st.markdown("Bir ders seçerek veya doğrudan metin yapıştırarak yapılandırılmış özet alabilirsiniz.")
        sum_mode = st.radio("Kaynak", ["Kayıtlı Ders", "Serbest Metin"], horizontal=True)
        col_len, col_slvl = st.columns(2)
        with col_len:
            length = st.selectbox(
                "Özet Uzunluğu",
                ["short", "medium", "detailed"],
                index=1,
                format_func=lambda x: {"short": "Kısa", "medium": "Orta", "detailed": "Detaylı"}[x],
            )
        with col_slvl:
            s_level = st.selectbox(
                "Hedef Seviye",
                ["beginner", "intermediate", "advanced"],
                format_func=lambda x: {"beginner": "Başlangıç", "intermediate": "Orta", "advanced": "İleri"}[x],
                key="sum_level",
            )

        lesson_id_arg = None
        title_arg = None
        content_arg = None
        if sum_mode == "Kayıtlı Ders":
            if not accessible_lessons:
                st.info("Kayıtlı olduğunuz bir derse erişim bulunamadı. 'Serbest Metin' modunu kullanabilirsiniz.")
            else:
                l_map = {item["id"]: item["label"] for item in accessible_lessons}
                lesson_id_arg = st.selectbox(
                    "Ders seçin", options=list(l_map.keys()), format_func=lambda k: l_map[k]
                )
        else:
            title_arg = st.text_input("Başlık", placeholder="Örn: Python Döngüleri")
            content_arg = st.text_area("Ders İçeriği", height=180, placeholder="Özetlenecek metni girin...")

        if st.button("✨ Özet Oluştur", type="primary"):
            if sum_mode == "Serbest Metin" and not (content_arg and content_arg.strip()):
                st.warning("Lütfen özetlenecek içeriği girin.")
            elif sum_mode == "Kayıtlı Ders" and lesson_id_arg is None:
                st.warning("Lütfen bir ders seçin.")
            else:
                with st.spinner("AI özet hazırlıyor..."):
                    try:
                        res = client.ai_summarize(
                            lesson_id=lesson_id_arg,
                            title=title_arg,
                            content=content_arg,
                            length=length,
                            level=s_level,
                        )
                        clear_api_cache()
                        st.success(res.get("summary", ""))
                        if res.get("key_concepts"):
                            st.markdown("**Anahtar Kavramlar:** " + ", ".join(res["key_concepts"]))
                        if res.get("important_notes"):
                            st.markdown("**Önemli Bilgiler:**")
                            for n in res["important_notes"]:
                                st.markdown(f"- {n}")
                        if res.get("learning_outcomes"):
                            st.markdown("**Öğrenme Kazanımları:**")
                            for o in res["learning_outcomes"]:
                                st.markdown(f"- {o}")
                        st.caption(f"Sağlayıcı: {res.get('provider')} ({res.get('model_name')})")
                    except APIClientError as exc:
                        handle_api_error(exc)

    with tab_eval:
        st.markdown("Açık uçlu bir soruya verdiğiniz cevabı referans cevapla karşılaştırarak öneri geri bildirimi alın.")
        with st.form("ai_analyze_form"):
            question = st.text_input("Soru", placeholder="Örn: Python'da list ve tuple arasındaki fark nedir?")
            reference = st.text_area("Referans Cevap", height=100)
            student_ans = st.text_area("Öğrenci Cevabı", height=120)
            criteria = st.text_input("Değerlendirme Kriterleri (isteğe bağlı)")
            submitted = st.form_submit_button("🔍 Cevabı Analiz Et", type="primary")

        if submitted:
            if not (question.strip() and reference.strip() and student_ans.strip()):
                st.warning("Lütfen soru, referans cevap ve öğrenci cevabı alanlarını doldurun.")
            else:
                with st.spinner("AI cevabı değerlendiriyor..."):
                    try:
                        res = client.ai_analyze_answer(
                            question=question,
                            reference_answer=reference,
                            student_answer=student_ans,
                            criteria=criteria,
                        )
                        clear_api_cache()
                        st.metric("Önerilen Puan", f"{res['score']} / 100")
                        st.write(res.get("feedback", ""))
                        c1, c2 = st.columns(2)
                        with c1:
                            st.markdown("**Güçlü Yönler**")
                            for s in res.get("strengths", []):
                                st.success(s)
                        with c2:
                            st.markdown("**Geliştirilebilir Alanlar**")
                            for imp in res.get("improvements", []):
                                st.warning(imp)
                        st.caption(
                            f"{res.get('advisory_note', '')} · {res.get('provider')} ({res.get('model_name')})"
                        )
                    except APIClientError as exc:
                        handle_api_error(exc)


render()
