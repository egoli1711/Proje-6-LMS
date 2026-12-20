# Sistem Mimarisi

```text
KULLANICI
    |
    v
STREAMLIT FRONTEND (app.py + frontend/)
    |   [HTTP / JSON via APIClient]
    v
FASTAPI BACKEND (backend/main.py + backend/api/)
    |
    +--> Auth & Security (backend/core/)
    +--> Business Services (backend/services/)
    +--> AI Service Facade (ai_service.py + ai/) ---> Gemini / Groq API
            |
            v
    SQLAlchemy ORM (database.py + models.py)
            |
            v
         SQLite (gelecekte PostgreSQL uyumlu)
```

## Temel Kurallar
1. Streamlit doğrudan veritabanına veya ORM modellerine erişmez.
2. Tüm rol/yetki doğrulamaları backend katmanında uygulanır.
3. AI API anahtarları yalnızca backend ortam değişkenlerinden okunur.
4. İş mantığı `backend/services/` katmanında tutulur.
