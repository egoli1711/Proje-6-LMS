# API Özeti (`/api/v1`)

Etkileşimli dokümantasyon: `http://localhost:8000/docs` ve `http://localhost:8000/redoc`.

- **Health:** `GET /health`
- **Auth:** `POST /auth/register`, `POST /auth/login`, `GET /auth/me`, `POST /auth/logout`
- **Users:** `GET /users/me`, `PATCH /users/me`, `GET /users` (admin), `PATCH /users/{id}` (admin)
- **Courses:** `GET /courses`, `GET /courses/my`, `GET /courses/{id}`, `POST /courses`, `PATCH /courses/{id}`, `DELETE /courses/{id}`
- **Lessons:** `GET /courses/{id}/lessons`, `POST /courses/{id}/lessons`, `GET /lessons/{id}`, `PATCH /lessons/{id}`, `DELETE /lessons/{id}`
- **Enrollments:** `POST /enrollments`, `GET /enrollments/me`, `GET /enrollments/course/{id}`
- **Progress:** `POST /progress/lessons/{id}/complete`, `GET /progress/courses/{id}`, `GET /progress/me`
- **Quizzes:** `GET /courses/{id}/quizzes`, `POST /quizzes`, `GET /quizzes/my-attempts`, `GET /quizzes/{id}`, `POST /quizzes/{id}/submit`, `GET /quizzes/{id}/results`
- **AI:** `POST /ai/summarize`, `POST /ai/generate-quiz`, `POST /ai/analyze-answer`, `POST /ai/tutor`, `GET /ai/usage`
- **Analytics:** `GET /analytics/admin`, `GET /analytics/instructor`, `GET /analytics/student`
