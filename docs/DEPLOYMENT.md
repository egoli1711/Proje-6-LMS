# Deployment Rehberi

## Seçenek 1 — Streamlit Community Cloud (Tek Repo, Hızlı Canlıya Alma)

`app.py`, `st.secrets` değerlerini otomatik okur ve `BACKEND_URL` yerel (`http://127.0.0.1:8000`) olduğunda FastAPI backend servisini aynı konteyner içinde loopback üzerinden otomatik başlatır.

1. [share.streamlit.io](https://share.streamlit.io) adresine GitHub hesabınızla giriş yapın.
2. **Create app** → **Yup, I have an app** seçin:
   - **Repository:** `egoli1711/Proje-6-LMS`
   - **Branch:** `main`
   - **Main file path:** `app.py`
   - **Advanced settings → Python version:** `3.12`
3. **Settings → Secrets** alanına [.streamlit/secrets.toml.example](../.streamlit/secrets.toml.example) içeriğini yapıştırın ve kendi anahtar/şifrelerinizi girin:
   - `JWT_SECRET_KEY`: güçlü rastgele değer
   - `GEMINI_API_KEY` ve/veya `GROQ_API_KEY`: AI özellikleri için
   - `AUTO_SEED_DEMO = "true"` + `SEED_*` değerleri: ilk açılışta demo hesaplarının otomatik oluşması için
4. **Deploy!** butonuna tıklayın.

> **Önemli Not (Veri Kalıcılığı):** Streamlit Community Cloud dosya sistemi geçicidir; konteyner yeniden başlatıldığında SQLite (`lms.db`) sıfırlanabilir. Gerçek kalıcı üretim ortamı için `Secrets` içindeki `DATABASE_URL` değerini bir PostgreSQL bağlantı adresine yönlendirin.

## Seçenek 2 — Ayrı Backend + Frontend Servisleri

1. **Ortam Değişkenleri:** Platform secret yöneticisinde `JWT_SECRET_KEY`, `DATABASE_URL`, `GEMINI_API_KEY` / `GROQ_API_KEY`, `CORS_ORIGINS` ve `BACKEND_URL` değerlerini tanımlayın.
2. **Backend Başlatma:** `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
3. **Frontend Başlatma:** `streamlit run app.py --server.port $PORT --server.headless true`
4. **Üretim Kontrolleri:** HTTPS aktif, güçlü `JWT_SECRET_KEY`, sınırlı `CORS_ORIGINS`, `/api/v1/health` 200 OK.
