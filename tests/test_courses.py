"""Phase 3 course and lesson CRUD + ownership tests."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_instructor_can_create_and_publish_course_and_lessons(
    client: TestClient,
    instructor_headers: dict[str, str],
    student_headers: dict[str, str],
) -> None:
    resp = client.post(
        "/api/v1/courses",
        headers=instructor_headers,
        json={
            "title": "Python 101",
            "description": "Temel Python eğitimi",
            "category": "Programming",
            "level": "beginner",
            "status": "draft",
        },
    )
    assert resp.status_code == 201
    course = resp.json()
    course_id = course["id"]
    assert course["status"] == "draft"

    # Draft course not visible to students
    student_list = client.get("/api/v1/courses", headers=student_headers)
    assert student_list.status_code == 200
    assert all(c["id"] != course_id for c in student_list.json())

    # Add two lessons (one published, one draft)
    l1 = client.post(
        f"/api/v1/courses/{course_id}/lessons",
        headers=instructor_headers,
        json={"title": "Giriş", "content": "Merhaba Python", "position": 1, "is_published": True},
    )
    assert l1.status_code == 201
    l2 = client.post(
        f"/api/v1/courses/{course_id}/lessons",
        headers=instructor_headers,
        json={"title": "Taslak", "content": "Gizli", "position": 2, "is_published": False},
    )
    assert l2.status_code == 201

    # Publish course
    pub = client.patch(
        f"/api/v1/courses/{course_id}",
        headers=instructor_headers,
        json={"status": "published"},
    )
    assert pub.status_code == 200
    assert pub.json()["status"] == "published"

    # Student sees published course with only published lesson count
    student_list_after = client.get("/api/v1/courses", headers=student_headers)
    found = [c for c in student_list_after.json() if c["id"] == course_id]
    assert len(found) == 1
    assert found[0]["lesson_count"] == 1

    # /courses/my returns instructor's courses
    my_courses = client.get("/api/v1/courses/my", headers=instructor_headers)
    assert my_courses.status_code == 200
    assert any(c["id"] == course_id for c in my_courses.json())


def test_student_cannot_create_course(client: TestClient, student_headers: dict[str, str]) -> None:
    resp = client.post(
        "/api/v1/courses",
        headers=student_headers,
        json={"title": "Unauthorized Course"},
    )
    assert resp.status_code == 403


def test_instructor_cannot_modify_other_instructors_course(
    client: TestClient,
    instructor_headers: dict[str, str],
    instructor2_headers: dict[str, str],
    admin_headers: dict[str, str],
) -> None:
    created = client.post(
        "/api/v1/courses",
        headers=instructor_headers,
        json={"title": "Owner Course", "status": "published"},
    )
    course_id = created.json()["id"]

    # Another instructor cannot update, archive, or add lessons
    assert (
        client.patch(
            f"/api/v1/courses/{course_id}",
            headers=instructor2_headers,
            json={"title": "Hijacked"},
        ).status_code
        == 403
    )
    assert client.delete(f"/api/v1/courses/{course_id}", headers=instructor2_headers).status_code == 403
    assert (
        client.post(
            f"/api/v1/courses/{course_id}/lessons",
            headers=instructor2_headers,
            json={"title": "Rogue Lesson"},
        ).status_code
        == 403
    )

    # Admin CAN update
    admin_patch = client.patch(
        f"/api/v1/courses/{course_id}",
        headers=admin_headers,
        json={"title": "Admin Approved Title"},
    )
    assert admin_patch.status_code == 200
    assert admin_patch.json()["title"] == "Admin Approved Title"


def test_archived_course_rejects_new_enrollments(
    client: TestClient,
    instructor_headers: dict[str, str],
    student_headers: dict[str, str],
) -> None:
    created = client.post(
        "/api/v1/courses",
        headers=instructor_headers,
        json={"title": "To Archive", "status": "published"},
    )
    course_id = created.json()["id"]
    archived = client.delete(f"/api/v1/courses/{course_id}", headers=instructor_headers)
    assert archived.status_code == 200
    assert archived.json()["status"] == "archived"

    enroll = client.post(
        "/api/v1/enrollments",
        headers=student_headers,
        json={"course_id": course_id},
    )
    assert enroll.status_code == 400
