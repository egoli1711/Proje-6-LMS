"""Performance optimization regression tests."""

from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from frontend.services.api_client import (
    APIClient,
    _get_shared_client,
    normalize_backend_url,
    token_cache_key,
)
from frontend.services.cloud_runtime import is_local_backend_url, sync_streamlit_secrets
from models import AIUsageLog, User


def test_process_time_header_present(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert "X-Process-Time-Ms" in response.headers
    elapsed = float(response.headers["X-Process-Time-Ms"])
    assert elapsed >= 0.0


def test_sqlite_pragmas_enabled(db_session: Session) -> None:
    fk = db_session.execute(text("PRAGMA foreign_keys")).scalar()
    journal = db_session.execute(text("PRAGMA journal_mode")).scalar()
    assert fk == 1
    assert str(journal).lower() == "wal"


def test_api_client_normalizes_localhost_and_pools_client() -> None:
    assert normalize_backend_url("http://localhost:8000") == "http://127.0.0.1:8000"
    assert normalize_backend_url("http://localhost:8000/") == "http://127.0.0.1:8000"
    assert normalize_backend_url("https://api.example.com/") == "https://api.example.com"

    client = APIClient(base_url="http://localhost:8000")
    assert client.base_url == "http://127.0.0.1:8000"

    c1 = _get_shared_client()
    c2 = _get_shared_client()
    assert c1 is c2

    # token_cache_key never leaks raw JWT value
    secret_tok = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.secret"
    digest = token_cache_key(secret_tok)
    assert secret_tok not in digest
    assert len(digest) == 16


def test_sql_aggregated_admin_analytics_and_ai_usage(
    client: TestClient,
    db_session: Session,
    admin_headers: dict[str, str],
    student_user: User,
) -> None:
    db_session.add_all(
        [
            AIUsageLog(
                user_id=student_user.id,
                feature="tutor",
                provider="gemini",
                model_name="m1",
                input_tokens=100,
                output_tokens=50,
                status="success",
            ),
            AIUsageLog(
                user_id=student_user.id,
                feature="summarize",
                provider="groq",
                model_name="m2",
                input_tokens=60,
                output_tokens=0,
                status="error",
            ),
        ]
    )
    db_session.commit()

    analytics = client.get("/api/v1/analytics/admin", headers=admin_headers)
    assert analytics.status_code == 200
    a_data = analytics.json()
    assert a_data["total_ai_requests"] == 2
    assert a_data["ai_by_feature"] == {"tutor": 1, "summarize": 1}
    assert a_data["ai_by_provider"] == {"gemini": 1, "groq": 1}
    assert a_data["ai_by_status"] == {"success": 1, "error": 1}

    usage = client.get("/api/v1/ai/usage", headers=admin_headers)
    assert usage.status_code == 200
    u_data = usage.json()
    assert u_data["total_requests"] == 2
    assert u_data["success_count"] == 1
    assert u_data["error_count"] == 1
    assert u_data["total_input_tokens"] == 160
    assert u_data["total_output_tokens"] == 50


def test_batched_enrollment_progress_and_instructor_analytics(
    client: TestClient,
    instructor_headers: dict[str, str],
    student_headers: dict[str, str],
    student2_headers: dict[str, str],
) -> None:
    c1 = client.post(
        "/api/v1/courses",
        headers=instructor_headers,
        json={"title": "Course A", "status": "published"},
    ).json()["id"]
    c2 = client.post(
        "/api/v1/courses",
        headers=instructor_headers,
        json={"title": "Course B", "status": "published"},
    ).json()["id"]
    l1 = client.post(
        f"/api/v1/courses/{c1}/lessons",
        headers=instructor_headers,
        json={"title": "A1", "content": "x", "position": 1},
    ).json()["id"]
    client.post(
        f"/api/v1/courses/{c1}/lessons",
        headers=instructor_headers,
        json={"title": "A2", "content": "y", "position": 2},
    )
    l3 = client.post(
        f"/api/v1/courses/{c2}/lessons",
        headers=instructor_headers,
        json={"title": "B1", "content": "z", "position": 1},
    ).json()["id"]

    client.post("/api/v1/enrollments", headers=student_headers, json={"course_id": c1})
    client.post("/api/v1/enrollments", headers=student_headers, json={"course_id": c2})
    client.post("/api/v1/enrollments", headers=student2_headers, json={"course_id": c1})

    client.post(f"/api/v1/progress/lessons/{l1}/complete", headers=student_headers)
    client.post(f"/api/v1/progress/lessons/{l3}/complete", headers=student_headers)

    my_enroll = {e["course_id"]: e["progress_percent"] for e in client.get("/api/v1/enrollments/me", headers=student_headers).json()}
    assert my_enroll[c1] == 50.0
    assert my_enroll[c2] == 100.0

    my_prog = client.get("/api/v1/progress/me", headers=student_headers).json()
    assert my_prog["total_completed_lessons"] == 2
    assert my_prog["overall_progress_percent"] == 66.67

    inst = client.get("/api/v1/analytics/instructor", headers=instructor_headers).json()
    by_id = {c["course_id"]: c for c in inst["courses"]}
    assert by_id[c1]["enrollment_count"] == 2
    assert by_id[c1]["avg_progress_percent"] == 25.0  # (50 + 0) / 2
    assert by_id[c2]["avg_progress_percent"] == 100.0


def test_cloud_runtime_helpers(monkeypatch) -> None:
    assert is_local_backend_url("http://127.0.0.1:8000") is True
    assert is_local_backend_url("http://localhost:8000") is True
    assert is_local_backend_url("https://my-api.onrender.com") is False

    monkeypatch.delenv("LMS_TEST_CLOUD_SECRET", raising=False)
    monkeypatch.delenv("LMS_TEST_CLOUD_NESTED", raising=False)
    count = sync_streamlit_secrets(
        {
            "LMS_TEST_CLOUD_SECRET": "ok-val",
            "LMS_TEST_CLOUD_NESTED": {"ignored": True},
        }
    )
    assert count == 1
