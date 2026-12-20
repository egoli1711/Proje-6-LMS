# Veritabanı Tasarımı

ORM: SQLAlchemy 2.0 (`DeclarativeBase`). Geliştirme veritabanı: SQLite (`PRAGMA foreign_keys=ON`). PostgreSQL'e geçiş için yalnızca `DATABASE_URL` güncellenebilir.

## Tablolar (`models.py`)
- `users`: Kimlik doğrulama ve roller (`admin`, `instructor`, `student`)
- `courses`: Kurs meta verileri ve yayın durumları (`draft`, `published`, `archived`)
- `lessons`: Kursa bağlı sıralı ders içerikleri
- `enrollments`: `(user_id, course_id)` unique kısıtlı öğrenci kayıtları
- `lesson_progress`: `(user_id, lesson_id)` unique kısıtlı tamamlama kayıtları
- `quizzes`, `questions`: Çoktan seçmeli sınavlar ve sorular
- `quiz_attempts`, `quiz_answers`: Quiz deneme skorları ve soru bazlı cevaplar
- `ai_usage_logs`: Yalnızca meta veri ve token sayıları (hassas öğrenci metni saklanmaz)
