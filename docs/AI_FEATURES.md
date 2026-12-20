# AI Özellikleri

`BaseAIProvider` arayüzü altında **Google Gemini** (`google-genai`) ve **Groq** (`groq`) desteklenir. Model adları kod içerisine sabitlenmez; `.env` üzerinden yapılandırılır (`GEMINI_MODEL`, `GROQ_MODEL`, `AI_PROVIDER`, `AI_MODEL`).

- **Ders Özeti (`/api/v1/ai/summarize`):** Yapılandırılmış özet, anahtar kavramlar, önemli notlar ve kazanımlar.
- **Quiz Üretimi (`/api/v1/ai/generate-quiz`):** Yalnızca eğitmen/admin; üretilen sorular Pydantic ile doğrulanır ve eğitmen onayı sonrası kaydedilir.
- **Cevap Analizi (`/api/v1/ai/analyze-answer`):** 0–100 puan, güçlü yönler, geliştirilebilir alanlar ve açıklayıcı öneri.
- **AI Öğrenme Asistanı (`/api/v1/ai/tutor`):** Ders bağlamıyla çalışan, prompt-injection korumalı asistan.
- **Fallback:** Birincil sağlayıcı hata verdiğinde yalnızca ikincil sağlayıcı yapılandırılmışsa otomatik geçiş yapılır.
- **Testler:** `tests/test_ai_service.py` mock provider kullanır; gerçek API çağrısı yapılmaz.
