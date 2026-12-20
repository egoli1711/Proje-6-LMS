# Güvenlik Önlemleri

- **Şifre Saklama:** Argon2id (`pwdlib[argon2]`)
- **Kimlik Doğrulama:** OAuth2 Password Flow + imzalı JWT (`PyJWT`) + logout token iptal listesi
- **Yetkilendirme:** Tüm rol ve sahiplik kontrolleri FastAPI backend üzerinde uygulanır (401/403)
- **Kayıt Güvenliği:** Yeni kayıtlar her zaman `student` rolüyle açılır
- **Quiz Gizliliği:** Öğrenci quiz çözerken doğru cevaplar API yanıtından gizlenir
- **Rate Limiting:** Login ve AI endpoint'lerinde kayan pencere limitleri (429)
- **Gizli Anahtarlar:** `.env` dosyası `.gitignore` kapsamındadır; API anahtarları kaynak koda yazılmaz
- **Hata Yönetimi:** Beklenmeyen sunucu hatalarında stack trace sızdırılmaz
- **AI Gizliliği:** `ai_usage_logs` tablosu öğrenci metinlerini saklamaz
