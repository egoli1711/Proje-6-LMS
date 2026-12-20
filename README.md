# 🎓 AI-Powered Learning Management System (LMS)

Python, **FastAPI**, **Streamlit**, **SQLAlchemy** ve **SQLite** ile geliştirilmiş; **Google Gemini** ve **Groq** API entegrasyonuna sahip rol tabanlı, yapay zeka destekli modern öğrenme yönetim platformu.

---

## 1. Proje Açıklaması
Bu platform, klasik kurs ve ders yönetimini yapay zeka destekli özetleme, otomatik quiz üretimi, açık uçlu cevap analizi ve ders odaklı öğrenme asistanı ile birleştirir.

## 2. Özellikler
- Rol tabanlı kimlik doğrulama (`Admin`, `Instructor`, `Student`) — Argon2id + JWT + token iptali
- Kurs ve ders yönetimi (taslak / yayında / arşivli)
- Öğrenci kayıtları ve otomatik ilerleme yüzdesi hesaplama
- Çoktan seçmeli quiz sistemi, otomatik puanlama ve sonuç gizliliği
- **AI Ders Özeti** (`POST /api/v1/ai/summarize`)
- **AI Quiz Üretici** (`POST /api/v1/ai/generate-quiz` — eğitmen onayı zorunlu)
- **AI Cevap Analizi** (`POST /api/v1/ai/analyze-answer`)
- **AI Öğrenme Asistanı** (`POST /api/v1/ai/tutor`)
- AI kullanım izleme (hassas öğrenci metni saklanmaz)
- Rol bazlı dashboard ve Plotly grafikleri

## 3. Kullanılan Teknolojiler
- **Backend:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0, PyJWT, pwdlib[argon2]
- **Frontend:** Streamlit, httpx, Pandas, Plotly
- **Veritabanı:** SQLite (PostgreSQL geçişine uyumlu)
- **AI:** Google Gemini (`google-genai`), Groq (`groq`)
- **Test & CI:** Pytest, GitHub Actions

## 4. Mimari Diyagram
```text
Kullanıcı -> Streamlit (app.py + frontend/) -> APIClient (HTTP)
          -> FastAPI (/api/v1/*) -> Services -> SQLAlchemy (SQLite)
                                            -> AIService (Gemini / Groq)
```

## 5. Kurulum
```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 6. Environment Değişkenleri
`.env.example` dosyasını `.env` olarak kopyalayıp değerleri güncelleyin:
- `DATABASE_URL` (varsayılan `sqlite:///./lms.db`)
- `JWT_SECRET_KEY` (güçlü rastgele değer)
- `GEMINI_API_KEY`, `GROQ_API_KEY` (en az biri AI özellikleri için gereklidir)
- `AI_PROVIDER` (`gemini` veya `groq`), `GEMINI_MODEL`, `GROQ_MODEL`
- `BACKEND_URL` (varsayılan `http://localhost:8000`)

## 7. Veritabanı ve Demo Verileri
```bash
python -m scripts.init_db
python -m scripts.seed_data
```

Demo hesaplarını oluşturmak için yerel `.env` dosyanızda `SEED_ADMIN_EMAIL`, `SEED_ADMIN_PASSWORD`, `SEED_INSTRUCTOR_EMAIL`, `SEED_INSTRUCTOR_PASSWORD`, `SEED_STUDENT_EMAIL` ve `SEED_STUDENT_PASSWORD` değişkenlerini tanımlayın, ardından `python -m scripts.seed_data` komutunu çalıştırın. Gerçek şifreler ve API anahtarları kaynak kodda saklanmaz.

## 8. Backend Başlatma
```bash
uvicorn backend.main:app --reload
```

## 9. Frontend Başlatma
```bash
streamlit run app.py
```

## 10. Adresler ve API Dokümantasyonu
- **Frontend:** `http://localhost:8501`
- **Backend:** `http://localhost:8000`
- **Swagger Docs:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`

## 11. Test Komutları
```bash
pytest -v
```

## 12. Ek Dokümantasyon
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- [docs/API.md](docs/API.md)
- [docs/DATABASE.md](docs/DATABASE.md)
- [docs/AI_FEATURES.md](docs/AI_FEATURES.md)
- [docs/SECURITY.md](docs/SECURITY.md)
- [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)

## 13. Deployment (Streamlit Community Cloud)
Proje **Streamlit Community Cloud** üzerinde doğrudan canlıya almaya hazırdır (`Main file path: app.py`, `Python: 3.12`).
`app.py`, `st.secrets` değişkenlerini otomatik yükler ve ayrı bir backend URL'i verilmediyse FastAPI servisini loopback (`127.0.0.1:8000`) üzerinde otomatik başlatır.
Örnek secret şablonu: [.streamlit/secrets.toml.example](.streamlit/secrets.toml.example) · Detaylı adımlar: [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## 14. Ekran Görüntüleri
Yerel uygulamayı başlattıktan sonra portföy sunumu için `docs/screenshots/` altına eklenebilir.

## 15. Geliştirme Yol Haritası
- v1.0 (MVP): Tamamlandı (Auth, LMS Core, Progress, AI, Quiz, UI, Tests, Docs)
- v1.1: Sertifika, kurs yorum/puanlama, bildirimler, kalıcı AI sohbet geçmişi
- v2.0: PostgreSQL, Redis, RAG tabanlı asistan, PDF içerik analizi
