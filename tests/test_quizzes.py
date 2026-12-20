"""Phase 6 quiz creation, grading, persistence, and privacy tests."""

from __future__ import annotations

from fastapi.testclient import TestClient


def _setup_course_and_quiz(
    client: TestClient,
    instructor_headers: dict[str, str],
) -> tuple[int, dict]:
    course_id = client.post(
        "/api/v1/courses",
        headers=instructor_headers,
        json={"title": "Python Quiz Course", "status": "published"},
    ).json()["id"]
    quiz = client.post(
        "/api/v1/quizzes",
        headers=instructor_headers,
        json={
            "course_id": course_id,
            "title": "Temel Python Quiz",
            "is_ai_generated": True,
            "questions": [
                {
                    "question_text": "Liste hangi sembolle tanımlanır?",
                    "options": ["{}", "[]", "()", "<>"],
                    "correct_answer": 1,
                    "explanation": "Köşeli parantez kullanılır.",
                    "points": 2,
                },
                {
                    "question_text": "Python'da fonksiyon anahtar kelimesi nedir?",
                    "options": ["func", "define", "def", "lambda_fn"],
                    "correct_answer": 2,
                    "explanation": "Fonksiyonlar def ile tanımlanır.",
                    "points": 3,
                },
            ],
        },
    ).json()
    return course_id, quiz


def test_quiz_student_hides_answers_grades_and_protects_results(
    client: TestClient,
    instructor_headers: dict[str, str],
    student_headers: dict[str, str],
    student2_headers: dict[str, str],
) -> None:
    course_id, quiz = _setup_course_and_quiz(client, instructor_headers)
    quiz_id = quiz["id"]

    # Enroll both students
    client.post("/api/v1/enrollments", headers=student_headers, json={"course_id": course_id})
    client.post("/api/v1/enrollments", headers=student2_headers, json={"course_id": course_id})

    # Student view must NOT expose correct_answer before submission
    student_quiz = client.get(f"/api/v1/quizzes/{quiz_id}", headers=student_headers)
    assert student_quiz.status_code == 200
    questions = student_quiz.json()["questions"]
    assert len(questions) == 2
    assert all(q["correct_answer"] is None for q in questions)

    # Submit: first question right (2 pts), second wrong (0 pts)
    q1_id, q2_id = questions[0]["id"], questions[1]["id"]
    submit = client.post(
        f"/api/v1/quizzes/{quiz_id}/submit",
        headers=student_headers,
        json={"answers": {str(q1_id): 1, str(q2_id): 0}},
    )
    assert submit.status_code == 201
    result = submit.json()
    assert result["score"] == 2
    assert result["max_score"] == 5
    assert result["percentage"] == 40.0

    # Student 1 sees own result in my-attempts and results
    my_attempts = client.get("/api/v1/quizzes/my-attempts", headers=student_headers).json()
    assert len(my_attempts) == 1
    assert my_attempts[0]["score"] == 2

    # Student 2 cannot see Student 1's results
    s2_results = client.get(f"/api/v1/quizzes/{quiz_id}/results", headers=student2_headers).json()
    assert s2_results == []

    # Instructor sees all attempts for own quiz
    inst_results = client.get(f"/api/v1/quizzes/{quiz_id}/results", headers=instructor_headers).json()
    assert len(inst_results) == 1
