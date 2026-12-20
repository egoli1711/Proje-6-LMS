"""Phase 4 learning progress calculation and access control tests."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_progress_zero_lessons_returns_zero_percent(
    client: TestClient,
    instructor_headers: dict[str, str],
    student_headers: dict[str, str],
) -> None:
    course_id = client.post(
        "/api/v1/courses",
        headers=instructor_headers,
        json={"title": "Empty Course", "status": "published"},
    ).json()["id"]
    client.post("/api/v1/enrollments", headers=student_headers, json={"course_id": course_id})

    progress = client.get(f"/api/v1/progress/courses/{course_id}", headers=student_headers)
    assert progress.status_code == 200
    data = progress.json()
    assert data["total_lessons"] == 0
    assert data["completed_lessons"] == 0
    assert data["progress_percent"] == 0.0


def test_progress_partial_full_idempotent_and_excludes_drafts(
    client: TestClient,
    instructor_headers: dict[str, str],
    student_headers: dict[str, str],
    student2_headers: dict[str, str],
) -> None:
    course_id = client.post(
        "/api/v1/courses",
        headers=instructor_headers,
        json={"title": "Data Science 101", "status": "published"},
    ).json()["id"]

    l1 = client.post(
        f"/api/v1/courses/{course_id}/lessons",
        headers=instructor_headers,
        json={"title": "Lesson 1", "content": "Intro", "position": 1, "is_published": True},
    ).json()["id"]
    l2 = client.post(
        f"/api/v1/courses/{course_id}/lessons",
        headers=instructor_headers,
        json={"title": "Lesson 2", "content": "Deep dive", "position": 2, "is_published": True},
    ).json()["id"]
    # Unpublished draft lesson must not count in denominator
    client.post(
        f"/api/v1/courses/{course_id}/lessons",
        headers=instructor_headers,
        json={"title": "Draft Lesson", "content": "WIP", "position": 3, "is_published": False},
    )

    # Unenrolled student blocked
    assert (
        client.post(f"/api/v1/progress/lessons/{l1}/complete", headers=student2_headers).status_code
        == 403
    )

    client.post("/api/v1/enrollments", headers=student_headers, json={"course_id": course_id})

    # Complete first lesson -> 50%
    c1 = client.post(f"/api/v1/progress/lessons/{l1}/complete", headers=student_headers)
    assert c1.status_code == 200
    assert c1.json()["course_progress_percent"] == 50.0
    assert c1.json()["total_lessons"] == 2

    # Completing again is idempotent -> still 50%
    c1_dup = client.post(f"/api/v1/progress/lessons/{l1}/complete", headers=student_headers)
    assert c1_dup.status_code == 200
    assert c1_dup.json()["completed_lessons"] == 1
    assert c1_dup.json()["course_progress_percent"] == 50.0

    # Complete second lesson -> 100%
    c2 = client.post(f"/api/v1/progress/lessons/{l2}/complete", headers=student_headers)
    assert c2.status_code == 200
    assert c2.json()["course_progress_percent"] == 100.0

    summary = client.get("/api/v1/progress/me", headers=student_headers)
    assert summary.status_code == 200
    s_data = summary.json()
    assert s_data["enrolled_courses_count"] == 1
    assert s_data["total_completed_lessons"] == 2
    assert s_data["overall_progress_percent"] == 100.0
    assert len(s_data["recent_completed"]) == 2
