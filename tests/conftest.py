"""Shared pytest fixtures for API and service tests."""

from __future__ import annotations

from collections.abc import Callable, Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

import models  # noqa: F401
from backend.core.security import create_access_token, hash_password, rate_limiter, token_blacklist
from backend.main import create_app
from database import Base, create_db_engine, get_db
from models import User


@pytest.fixture(autouse=True)
def reset_security_state() -> Generator[None, None, None]:
    """Reset in-memory rate limiter and token blacklist between tests."""
    rate_limiter.reset()
    token_blacklist.clear()
    yield
    rate_limiter.reset()
    token_blacklist.clear()


@pytest.fixture()
def test_engine(tmp_path: Path) -> Generator[Engine, None, None]:
    """Create an isolated temporary SQLite database per test."""
    db_file = tmp_path / "test_lms.db"
    engine = create_db_engine(f"sqlite:///{db_file}")
    Base.metadata.create_all(bind=engine)
    try:
        yield engine
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def db_session(test_engine: Engine) -> Generator[Session, None, None]:
    """Yield a SQLAlchemy session bound to the isolated test database."""
    testing_session_local = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    session = testing_session_local()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(test_engine: Engine) -> Generator[TestClient, None, None]:
    """Return a FastAPI TestClient wired to the isolated test database."""
    testing_session_local = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    app = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        db = testing_session_local()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def make_user(db_session: Session) -> Callable[..., User]:
    """Factory fixture to create persisted users with hashed passwords."""

    def _create(
        email: str,
        full_name: str = "Test User",
        password: str = "StrongPass123!",
        role: str = "student",
        is_active: bool = True,
    ) -> User:
        user = User(
            full_name=full_name,
            email=email.lower(),
            password_hash=hash_password(password),
            role=role,
            is_active=is_active,
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)
        return user

    return _create


def auth_headers_for(user: User) -> dict[str, str]:
    token, _jti = create_access_token(subject=str(user.id), role=user.role)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def admin_user(make_user: Callable[..., User]) -> User:
    return make_user("admin@test.local", "Admin User", role="admin")


@pytest.fixture()
def instructor_user(make_user: Callable[..., User]) -> User:
    return make_user("instructor@test.local", "Instructor One", role="instructor")


@pytest.fixture()
def instructor2_user(make_user: Callable[..., User]) -> User:
    return make_user("instructor2@test.local", "Instructor Two", role="instructor")


@pytest.fixture()
def student_user(make_user: Callable[..., User]) -> User:
    return make_user("student@test.local", "Student One", role="student")


@pytest.fixture()
def student2_user(make_user: Callable[..., User]) -> User:
    return make_user("student2@test.local", "Student Two", role="student")


@pytest.fixture()
def admin_headers(admin_user: User) -> dict[str, str]:
    return auth_headers_for(admin_user)


@pytest.fixture()
def instructor_headers(instructor_user: User) -> dict[str, str]:
    return auth_headers_for(instructor_user)


@pytest.fixture()
def instructor2_headers(instructor2_user: User) -> dict[str, str]:
    return auth_headers_for(instructor2_user)


@pytest.fixture()
def student_headers(student_user: User) -> dict[str, str]:
    return auth_headers_for(student_user)


@pytest.fixture()
def student2_headers(student2_user: User) -> dict[str, str]:
    return auth_headers_for(student2_user)
