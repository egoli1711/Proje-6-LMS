"""Instructor studio: course/lesson management, AI quiz generator with review, and student tracking."""

from __future__ import annotations

import streamlit as st

from frontend.components.navbar import render_page_header
from frontend.services.api_client import (
    APIClientError,
    cached_course_lessons,
    cached_my_courses,
    clear_api_cache,
    get_session_client,
    handle_api_error,
)
from frontend.styles.theme import status_label_tr


def render() -> None:
    user = st.session_state.get("user") or {}
    if user.get("role") not in ("instructor", "admin"):
        st.error("Bu sayfaya yalnızca Eğitmen ve Yönetici rolleri erişebilir.")
        return

    render_page_header(
        "Eğitmen Stüdyosu",
        "Kurs ve ders oluşturun, AI ile quiz hazırlayıp onaylayın, öğrenci ilerlemelerini izleyin.",
        icon="🧑‍🏫",
    )
    client = get_session_client()

    tab_courses, tab_lessons, tab_quiz, tab_students = st.tabs(
        ["📚 Kurs Yönetimi", "📖 Ders Yönetimi", "✨ AI Quiz Oluştur", "👥 Öğrenci İlerlemesi"]
    )

    try:
        my_courses = cached_my_courses()
    except APIClientError as exc:
        handle_api_error(exc)
        return

    with tab_courses:
        st.markdown("#### Yeni Kurs Oluştur")
        with st.form("create_course_form"):
            c1, c2 = st.columns(2)
            with c1:
                title = st.text_input("Kurs Başlığı")
                category = st.text_input("Kategori", value="Programming")
            with c2:
                level = st.selectbox(
                    "Seviye",
                    ["beginner", "intermediate", "advanced"],
                    format_func=lambda x: {"beginner": "Başlangıç", "intermediate": "Orta", "advanced": "İleri"}[x],
                )
                status = st.selectbox(
                    "Durum",
                    ["draft", "published"],
                    format_func=status_label_tr,
                )
            description = st.text_area("Kurs Açıklaması", height=100)
            submitted = st.form_submit_button("➕ Kursu Oluştur", type="primary")
        if submitted:
            if len(title.strip()) < 3:
                st.warning("Kurs başlığı en az 3 karakter olmalıdır.")
            else:
                try:
                    client.create_course(
                        {
                            "title": title.strip(),
                            "description": description.strip(),
                            "category": category.strip() or "General",
                            "level": level,
                            "status": status,
                        }
                    )
                    clear_api_cache()
                    st.success("Kurs oluşturuldu!")
                    st.rerun()
                except APIClientError as exc:
                    handle_api_error(exc)

        st.divider()
        st.markdown("#### Mevcut Kurslarım")
        if not my_courses:
            st.info("Henüz bir kursunuz yok.")
        else:
            for course in my_courses:
                with st.expander(
                    f"{course['title']} — [{status_label_tr(course['status'])}] ({course['lesson_count']} ders)"
                ):
                    with st.form(f"edit_course_{course['id']}"):
                        new_title = st.text_input("Başlık", value=course["title"])
                        new_desc = st.text_area("Açıklama", value=course["description"])
                        new_status = st.selectbox(
                            "Yayın Durumu",
                            ["draft", "published", "archived"],
                            index=["draft", "published", "archived"].index(course["status"]),
                            format_func=status_label_tr,
                        )
                        if st.form_submit_button("💾 Güncelle"):
                            try:
                                client.update_course(
                                    course["id"],
                                    {"title": new_title, "description": new_desc, "status": new_status},
                                )
                                clear_api_cache()
                                st.success("Kurs güncellendi.")
                                st.rerun()
                            except APIClientError as exc:
                                handle_api_error(exc)

    with tab_lessons:
        if not my_courses:
            st.info("Ders eklemek için önce bir kurs oluşturun.")
        else:
            c_map = {c["id"]: c["title"] for c in my_courses}
            sel_cid = st.selectbox(
                "Kurs Seçin",
                options=list(c_map.keys()),
                format_func=lambda k: c_map[k],
                key="lesson_course_sel",
            )
            try:
                lessons = cached_course_lessons(sel_cid)
            except APIClientError as exc:
                handle_api_error(exc)
                lessons = []

            with st.expander("➕ Yeni Ders Ekle", expanded=True):
                with st.form(f"add_lesson_form_{sel_cid}"):
                    col1, col2, col3 = st.columns([3, 1, 1])
                    with col1:
                        l_title = st.text_input("Ders Başlığı")
                    with col2:
                        l_pos = st.number_input("Sıra", min_value=1, value=len(lessons) + 1)
                    with col3:
                        l_pub = st.checkbox("Yayında", value=True)
                    l_content = st.text_area("Ders İçeriği (Markdown desteklenir)", height=150)
                    l_video = st.text_input("Video Bağlantısı (isteğe bağlı)")
                    l_doc = st.text_input("Doküman Bağlantısı (isteğe bağlı)")
                    if st.form_submit_button("Dersi Kaydet", type="primary"):
                        if len(l_title.strip()) < 2:
                            st.warning("Ders başlığı en az 2 karakter olmalıdır.")
                        else:
                            try:
                                client.create_lesson(
                                    sel_cid,
                                    {
                                        "title": l_title.strip(),
                                        "content": l_content,
                                        "video_url": l_video.strip() or None,
                                        "document_url": l_doc.strip() or None,
                                        "position": int(l_pos),
                                        "is_published": l_pub,
                                    },
                                )
                                clear_api_cache()
                                st.success("Ders eklendi!")
                                st.rerun()
                            except APIClientError as exc:
                                handle_api_error(exc)

            st.markdown("#### Kurstaki Dersler")
            for lesson in lessons:
                with st.expander(
                    f"{lesson['position']}. {lesson['title']} ({'Yayında' if lesson['is_published'] else 'Taslak'})"
                ):
                    st.write(lesson["content"][:300] + ("..." if len(lesson["content"]) > 300 else ""))
                    if st.button("🗑️ Dersi Sil", key=f"del_lesson_{lesson['id']}"):
                        try:
                            client.delete_lesson(lesson["id"])
                            clear_api_cache()
                            st.success("Ders silindi.")
                            st.rerun()
                        except APIClientError as exc:
                            handle_api_error(exc)

    with tab_quiz:
        if not my_courses:
            st.info("Quiz oluşturmak için önce bir kurs oluşturun.")
        else:
            c_map = {c["id"]: c["title"] for c in my_courses}
            q_cid = st.selectbox(
                "Kurs",
                options=list(c_map.keys()),
                format_func=lambda k: c_map[k],
                key="quiz_course_sel",
            )
            try:
                q_lessons = cached_course_lessons(q_cid)
            except APIClientError:
                q_lessons = []

            lesson_opts = {None: "Serbest metin ile üret"}
            for l in q_lessons:
                lesson_opts[l["id"]] = f"{l['position']}. {l['title']}"
            q_lid = st.selectbox("Kaynak Ders", options=list(lesson_opts.keys()), format_func=lambda k: lesson_opts[k])

            raw_content = ""
            if q_lid is None:
                raw_content = st.text_area("Ders Metni", height=140, placeholder="Soru üretilecek metni yapıştırın...")

            c1, c2 = st.columns(2)
            with c1:
                num_q = st.slider("Soru Sayısı", min_value=1, max_value=10, value=3)
            with c2:
                difficulty = st.selectbox("Zorluk", ["easy", "medium", "hard"], index=1)

            if st.button("🤖 AI ile Taslak Quiz Üret", type="primary"):
                with st.spinner("AI soruları hazırlıyor..."):
                    try:
                        generated = client.ai_generate_quiz(
                            lesson_id=q_lid,
                            content=raw_content if q_lid is None else None,
                            num_questions=num_q,
                            difficulty=difficulty,
                            language="Turkish",
                        )
                        clear_api_cache()
                        st.session_state["generated_quiz_draft"] = {
                            "course_id": q_cid,
                            "lesson_id": q_lid,
                            "questions": generated["questions"],
                            "provider": generated["provider"],
                            "model_name": generated["model_name"],
                        }
                        st.success(generated.get("advisory_note", "Taslak quiz oluşturuldu."))
                    except APIClientError as exc:
                        handle_api_error(exc)

            draft = st.session_state.get("generated_quiz_draft")
            if draft and draft.get("course_id") == q_cid:
                st.divider()
                st.markdown("#### Eğitmen Kontrolü ve Kaydetme")
                st.caption(
                    f"Sağlayıcı: {draft['provider']} ({draft['model_name']}) — Kaydetmeden önce tüm soruları gözden geçirin."
                )
                with st.form("save_ai_quiz_form"):
                    quiz_title = st.text_input("Quiz Başlığı", value="AI Destekli Değerlendirme Quiz'i")
                    edited_questions = []
                    for idx, item in enumerate(draft["questions"], start=1):
                        st.markdown(f"**Soru {idx}**")
                        q_text = st.text_input(f"Soru metni {idx}", value=item["question"])
                        opts = item["options"]
                        correct_idx = st.selectbox(
                            f"Doğru seçenek {idx}",
                            options=list(range(len(opts))),
                            index=int(item["correct_answer"]),
                            format_func=lambda i, o=opts: f"{i + 1}) {o[i]}",
                        )
                        exp = st.text_input(f"Açıklama {idx}", value=item.get("explanation", ""))
                        edited_questions.append(
                            {
                                "question_text": q_text,
                                "options": opts,
                                "correct_answer": int(correct_idx),
                                "explanation": exp,
                                "points": 1,
                            }
                        )
                    if st.form_submit_button("✅ Onayla ve Quizi Yayınla", type="primary"):
                        try:
                            client.create_quiz(
                                {
                                    "course_id": q_cid,
                                    "lesson_id": draft.get("lesson_id"),
                                    "title": quiz_title.strip(),
                                    "is_ai_generated": True,
                                    "questions": edited_questions,
                                }
                            )
                            clear_api_cache()
                            st.session_state.pop("generated_quiz_draft", None)
                            st.success("Quiz onaylandı ve öğrencilere açıldı!")
                        except APIClientError as exc:
                            handle_api_error(exc)

    with tab_students:
        if not my_courses:
            st.info("Henüz kursunuz bulunmuyor.")
        else:
            c_map = {c["id"]: c["title"] for c in my_courses}
            s_cid = st.selectbox(
                "Öğrenci listesini görüntülenecek kurs",
                options=list(c_map.keys()),
                format_func=lambda k: c_map[k],
                key="roster_course_sel",
            )
            try:
                roster = client.get_course_enrollments(s_cid)
            except APIClientError as exc:
                handle_api_error(exc)
                return
            if not roster:
                st.info("Bu kursa henüz öğrenci kaydolmamış.")
            else:
                import pandas as pd

                df = pd.DataFrame(roster)[
                    [
                        "full_name",
                        "email",
                        "completed_lessons",
                        "total_lessons",
                        "progress_percent",
                        "enrolled_at",
                    ]
                ]
                df["enrolled_at"] = df["enrolled_at"].astype(str).str[:10]
                st.dataframe(
                    df.rename(
                        columns={
                            "full_name": "Öğrenci",
                            "email": "E-posta",
                            "completed_lessons": "Tamamlanan",
                            "total_lessons": "Toplam Ders",
                            "progress_percent": "İlerleme (%)",
                            "enrolled_at": "Kayıt Tarihi",
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                )


render()
