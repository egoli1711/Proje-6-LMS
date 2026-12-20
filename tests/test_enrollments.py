"""Phase 3 enrollment and privacy tests."""

from __future__ import annotations

from fastapi.testclient import TestClient


def _create_published_course_with_lesson(
    client: TestClient,
    instructor_headers: dict[str, str],
) -> tuple[int, int]:
    course = client.post(
        "/api/v1/courses",
        headers=instructor_headers,
        json={"title": "FastAPI Mastery", "category": "Backend", "status": "published"},
    ).json()
    lesson = client.post(
        f"/api/v1/courses/{course['id']}/lessons",
        headers=instructor_headers,
        json={"title": "Routing", "content": "FastAPI routers guide", "position": 1},
    ).json()
    return course["id"], lesson["id"]


def test_student_enrollment_and_duplicate_blocked(
    client: TestClient,
    instructor_headers: dict[str, str],
    student_headers: dict[str, str],
    student2_headers: dict[str, str],
) -> None:
    course_id, lesson_id = _create_published_course_with_lesson(client, instructor_headers)

    # Unenrolled student cannot read lesson detail
    assert client.get(f"/api/v1/lessons/{lesson_id}", headers=student_headers).status_code == 403

    # First enrollment succeeds
    first = client.post(
        "/api/v1/enrollments",
        headers=student_headers,
        json={"course_id": course_id},
    )
    assert first.status_code == 201

    # Duplicate enrollment blocked
    second = client.post(
        "/api/v1/enrollments",
        headers=student_headers,
        json={"course_id": course_id},
    )
    assert second.status_code == 409

    # Enrolled student can read lesson and see own enrollment
    assert client.get(f"/api/v1/lessons/{lesson_id}", headers=student_headers).status_code == 200
    my_enrollments = client.get("/api/v1/enrollments/me", headers=student_headers).json()
    assert len(my_enrollments) == 1
    assert my_enrollments[0]["course_id"] == course_id

    # Other student does not see first student's enrollment and cannot list course enrollments
    assert client.get("/api/v1/enrollments/me", headers=student2_headers).json() == []
    assert (
        client.get(f"/api/v1/enrollments/course/{course_id}", headers=student2_headers).status_code
        == 403
    )

    # Owning instructor can list enrolled students
    roster = client.get(f"/api/v1/enrollments/course/{course_id}", headers=instructor_headers)
    assert roster.status_code == 200
    assert len(roster.json()) == 1
