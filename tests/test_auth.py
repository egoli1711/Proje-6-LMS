"""Phase 2 authentication, JWT revocation, rate limiting, and user role tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.core.config import get_settings
from models import User


def test_register_success_forces_student_role(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "New Learner",
            "email": "Learner@Example.com",
            "password": "Password123!",
            "role": "admin",  # must be ignored / never escalate privilege
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "learner@example.com"
    assert data["role"] == "student"
    assert data["is_active"] is True


def test_register_duplicate_email_blocked(client: TestClient) -> None:
    payload = {
        "full_name": "Dup User",
        "email": "dup@example.com",
        "password": "Password123!",
    }
    first = client.post("/api/v1/auth/register", json=payload)
    assert first.status_code == 201
    second = client.post("/api/v1/auth/register", json=payload)
    assert second.status_code == 409


def test_login_success_and_me_endpoint(client: TestClient, student_user: User) -> None:
    response = client.post(
        "/api/v1/auth/login",
        data={"username": student_user.email, "password": "StrongPass123!"},
    )
    assert response.status_code == 200
    token_data = response.json()
    assert token_data["token_type"] == "bearer"
    headers = {"Authorization": f"Bearer {token_data['access_token']}"}

    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == student_user.email


def test_login_wrong_password_rejected(client: TestClient, student_user: User) -> None:
    response = client.post(
        "/api/v1/auth/login",
        data={"username": student_user.email, "password": "WrongPassword!"},
    )
    assert response.status_code == 401


def test_login_inactive_user_rejected(client: TestClient, make_user) -> None:
    user = make_user("inactive@test.local", is_active=False)
    response = client.post(
        "/api/v1/auth/login",
        data={"username": user.email, "password": "StrongPass123!"},
    )
    assert response.status_code == 401


def test_invalid_token_and_missing_token_rejected(client: TestClient) -> None:
    assert client.get("/api/v1/auth/me").status_code == 401
    assert (
        client.get("/api/v1/auth/me", headers={"Authorization": "Bearer not-a-jwt"}).status_code
        == 401
    )


def test_logout_revokes_token(client: TestClient, student_user: User) -> None:
    login_resp = client.post(
        "/api/v1/auth/login",
        data={"username": student_user.email, "password": "StrongPass123!"},
    )
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    assert client.get("/api/v1/auth/me", headers=headers).status_code == 200
    logout_resp = client.post("/api/v1/auth/logout", headers=headers)
    assert logout_resp.status_code == 200
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401


def test_login_rate_limiting(client: TestClient, student_user: User) -> None:
    limit = get_settings().login_rate_limit_max
    for _ in range(limit):
        resp = client.post(
            "/api/v1/auth/login",
            data={"username": student_user.email, "password": "WrongPassword!"},
        )
        assert resp.status_code == 401
    blocked = client.post(
        "/api/v1/auth/login",
        data={"username": student_user.email, "password": "WrongPassword!"},
    )
    assert blocked.status_code == 429


def test_profile_update_and_admin_user_management(
    client: TestClient,
    admin_headers: dict[str, str],
    student_headers: dict[str, str],
    student_user: User,
) -> None:
    # Student cannot list all users
    assert client.get("/api/v1/users", headers=student_headers).status_code == 403

    # Student can update own profile
    upd = client.patch(
        "/api/v1/users/me",
        headers=student_headers,
        json={"full_name": "Updated Student"},
    )
    assert upd.status_code == 200
    assert upd.json()["full_name"] == "Updated Student"

    # Admin can list users and promote user role
    users_resp = client.get("/api/v1/users", headers=admin_headers)
    assert users_resp.status_code == 200
    assert any(u["id"] == student_user.id for u in users_resp.json())

    promote = client.patch(
        f"/api/v1/users/{student_user.id}",
        headers=admin_headers,
        json={"role": "instructor", "is_active": True},
    )
    assert promote.status_code == 200
    assert promote.json()["role"] == "instructor"
