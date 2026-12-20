"""Phase 6 cross-cutting RBAC permission matrix and analytics tests."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_analytics_and_admin_permissions_matrix(
    client: TestClient,
    admin_headers: dict[str, str],
    instructor_headers: dict[str, str],
    instructor2_headers: dict[str, str],
    student_headers: dict[str, str],
) -> None:
    # Unauthenticated blocked everywhere
    for path in ["/api/v1/courses", "/api/v1/users/me", "/api/v1/analytics/student", "/api/v1/ai/usage"]:
        assert client.get(path).status_code == 401

    # Admin analytics strictly admin only
    assert client.get("/api/v1/analytics/admin", headers=student_headers).status_code == 403
    assert client.get("/api/v1/analytics/admin", headers=instructor_headers).status_code == 403
    admin_stats = client.get("/api/v1/analytics/admin", headers=admin_headers)
    assert admin_stats.status_code == 200
    assert admin_stats.json()["total_users"] >= 4

    # Instructor analytics blocked for students
    assert client.get("/api/v1/analytics/instructor", headers=student_headers).status_code == 403
    inst_stats = client.get("/api/v1/analytics/instructor", headers=instructor_headers)
    assert inst_stats.status_code == 200

    # Student analytics accessible to student
    stu_stats = client.get("/api/v1/analytics/student", headers=student_headers)
    assert stu_stats.status_code == 200
    assert "overall_progress_percent" in stu_stats.json()

    # Non-owning instructor cannot view another instructor's course roster or quiz results
    course_id = client.post(
        "/api/v1/courses",
        headers=instructor_headers,
        json={"title": "Private Course", "status": "published"},
    ).json()["id"]
    quiz_id = client.post(
        "/api/v1/quizzes",
        headers=instructor_headers,
        json={
            "course_id": course_id,
            "title": "Private Quiz",
            "questions": [
                {
                    "question_text": "2+2?",
                    "options": ["3", "4"],
                    "correct_answer": 1,
                    "points": 1,
                }
            ],
        },
    ).json()["id"]

    assert (
        client.get(f"/api/v1/enrollments/course/{course_id}", headers=instructor2_headers).status_code
        == 403
    )
    assert (
        client.get(f"/api/v1/quizzes/{quiz_id}/results", headers=instructor2_headers).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/quizzes",
            headers=student_headers,
            json={
                "course_id": course_id,
                "title": "Student Hack Quiz",
                "questions": [{"question_text": "X?", "options": ["A", "B"], "correct_answer": 0}],
            },
        ).status_code
        == 403
    )
