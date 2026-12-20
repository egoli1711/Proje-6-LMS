"""Streamlit entry point for the AI-Powered LMS.

Strictly communicates with the FastAPI backend via pooled APIClient.
"""

from __future__ import annotations

import streamlit as st

from frontend.components.sidebar import render_sidebar
from frontend.services.api_client import APIClient, APIClientError, clear_auth_session
from frontend.services.cloud_runtime import ensure_backend_running
from frontend.styles.theme import inject_theme


def _render_auth_screen() -> None:
    left, right = st.columns([1.15, 1], gap="large")

    with left:
        st.markdown(
            """
            <div class="lms-hero" style="padding:2.3rem 2.1rem; margin-bottom:1.1rem;">
                <div style="font-size:0.78rem; font-weight:700; letter-spacing:0.08em; text-transform:uppercase; color:#93C5FD; margin-bottom:0.5rem;">
                    AI-POWERED EDUCATION PLATFORM
                </div>
                <h1 style="font-size:2.1rem; line-height:1.2;">🎓 Öğrenmeyi Yapay Zeka ile Hızlandırın</h1>
                <p style="font-size:1rem; margin-top:0.6rem;">
                    Rol tabanlı kurs yönetimi, otomatik ilerleme takibi, akıllı quiz üretimi ve ders odaklı AI asistan tek platformda.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(
            """
            <div class="lms-feature-pill">
                <b style="color:#0F172A;">🤖 Kişisel AI Öğrenme Asistanı</b>
                <div class="lms-muted">Ders içeriğine göre özet çıkarın, anlık soru sorun ve açık uçlu yanıtlarınıza öneri geri bildirimi alın.</div>
            </div>
            <div class="lms-feature-pill">
                <b style="color:#0F172A;">📊 Canlı İlerleme ve Analitik</b>
                <div class="lms-muted">Öğrenci, eğitmen ve yönetici rolleri için özelleştirilmiş paneller ve performans grafikleri.</div>
            </div>
            <div class="lms-feature-pill">
                <b style="color:#0F172A;">🔒 Güvenli ve Modüler Mimari</b>
                <div class="lms-muted">Argon2id şifreleme, JWT kimlik doğrulama, API katman izolasyonu ve rate limiting koruması.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with right:
        st.markdown(
            """
            <div style="margin-top:0.6rem; margin-bottom:0.6rem;">
                <div style="font-size:1.35rem; font-weight:800; color:#0F172A;">Hesabınıza Erişin</div>
                <div class="lms-muted">Devam etmek için giriş yapın veya ücretsiz öğrenci hesabı oluşturun.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        tab_login, tab_register = st.tabs(["🔑 Giriş Yap", "📝 Kayıt Ol"])

        with tab_login:
            with st.form("login_form"):
                email = st.text_input("E-posta", placeholder="ornek@lms.local")
                password = st.text_input("Şifre", type="password", placeholder="••••••••")
                submitted = st.form_submit_button(
                    "Giriş Yap", type="primary", use_container_width=True
                )

            if submitted:
                if not email.strip() or not password:
                    st.warning("Lütfen e-posta ve şifre alanlarını doldurun.")
                else:
                    with st.spinner("Giriş yapılıyor..."):
                        try:
                            client = APIClient()
                            token_data = client.login(email.strip(), password)
                            access_token = token_data["access_token"]
                            user = APIClient(token=access_token).get_me()
                            st.session_state["access_token"] = access_token
                            st.session_state["user"] = user
                            st.rerun()
                        except APIClientError as exc:
                            st.error(exc.message)

            st.caption(
                "🔒 Yerel demo hesapları `.env` dosyanızdaki `SEED_*` değişkenleri ile oluşturulur."
            )

        with tab_register:
            with st.form("register_form"):
                full_name = st.text_input("Ad Soyad", placeholder="Adınız Soyadınız")
                reg_email = st.text_input("E-posta Adresi", placeholder="adiniz@ornek.com")
                reg_password = st.text_input("Şifre (en az 8 karakter)", type="password")
                reg_submit = st.form_submit_button(
                    "Hesap Oluştur", type="primary", use_container_width=True
                )

            if reg_submit:
                if len(full_name.strip()) < 2 or not reg_email.strip() or len(reg_password) < 8:
                    st.warning("Lütfen tüm alanları geçerli şekilde doldurun (şifre en az 8 karakter).")
                else:
                    with st.spinner("Hesabınız oluşturuluyor..."):
                        try:
                            APIClient().register(full_name.strip(), reg_email.strip(), reg_password)
                            st.success("Kayıt başarılı! Şimdi 'Giriş Yap' sekmesinden oturum açabilirsiniz.")
                        except APIClientError as exc:
                            st.error(exc.message)


def _build_navigation(role: str) -> list[st.Page]:
    pages: list[st.Page] = [
        st.Page("frontend/pages/1_Dashboard.py", title="Ana Panel", icon="📊", default=True),
        st.Page("frontend/pages/2_Courses.py", title="Kurslar", icon="📚"),
        st.Page("frontend/pages/3_My_Learning.py", title="Öğrenim Alanım", icon="🎓"),
        st.Page("frontend/pages/4_AI_Assistant.py", title="AI Asistan", icon="🤖"),
        st.Page("frontend/pages/5_Quizzes.py", title="Quizler", icon="📝"),
    ]
    if role in ("instructor", "admin"):
        pages.append(st.Page("frontend/pages/6_Instructor.py", title="Eğitmen Stüdyosu", icon="🧑‍🏫"))
    if role == "admin":
        pages.append(st.Page("frontend/pages/7_Admin.py", title="Yönetici Paneli", icon="🛡️"))
    pages.append(st.Page("frontend/pages/8_Profile.py", title="Profilim", icon="👤"))
    return pages


def main() -> None:
    st.set_page_config(
        page_title="AI-Powered LMS",
        page_icon="🎓",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_theme()
    runtime = ensure_backend_running()
    if not runtime.get("ready"):
        st.warning(
            "Backend API servisine şu anda ulaşılamıyor. "
            "Streamlit Cloud'da `Secrets` ayarlarınızı kontrol edin veya yerel ortamda FastAPI sunucusunu başlatın."
        )

    token = st.session_state.get("access_token")
    user = st.session_state.get("user")

    if not token or not user:
        _render_auth_screen()
        return

    render_sidebar()
    try:
        role = user.get("role", "student")
        nav = st.navigation(_build_navigation(role))
        nav.run()
    except APIClientError as exc:
        if exc.status_code == 401:
            clear_auth_session()
            st.rerun()
        st.error(exc.message)


if __name__ == "__main__":
    main()
