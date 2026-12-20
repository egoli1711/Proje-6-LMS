"""Phase 8 security regression tests: error sanitization and architecture isolation."""

from __future__ import annotations

import re
from pathlib import Path

from fastapi.testclient import TestClient


def test_unhandled_exception_does_not_leak_traceback(client: TestClient) -> None:
    app = client.app

    @app.get("/api/v1/_test_boom")
    def boom() -> None:
        raise RuntimeError("SENSITIVE_DB_PASSWORD_LEAK")

    non_raising_client = TestClient(app, raise_server_exceptions=False)
    resp = non_raising_client.get("/api/v1/_test_boom")
    assert resp.status_code == 500
    body = resp.json()
    assert body["detail"] == "Internal server error"
    assert body["error_code"] == "INTERNAL_ERROR"
    assert "SENSITIVE_DB_PASSWORD_LEAK" not in resp.text
    assert "Traceback" not in resp.text


def test_frontend_has_no_database_or_orm_imports() -> None:
    root = Path(__file__).resolve().parent.parent
    forbidden = re.compile(r"^\s*(?:from|import)\s+(?:database|models|sqlalchemy)\b", re.MULTILINE)
    files = [root / "app.py", *(root / "frontend").rglob("*.py")]
    for file_path in files:
        content = file_path.read_text(encoding="utf-8")
        assert forbidden.search(content) is None, f"Forbidden import in {file_path}"


def test_no_hardcoded_api_keys_in_source() -> None:
    root = Path(__file__).resolve().parent.parent
    key_patterns = [
        re.compile(r"AIza[0-9A-Za-z\-_]{35}"),
        re.compile(r"gsk_[0-9A-Za-z]{20,}"),
    ]
    for folder in ("backend", "frontend", "ai", "scripts"):
        for py_file in (root / folder).rglob("*.py"):
            content = py_file.read_text(encoding="utf-8")
            for pattern in key_patterns:
                assert pattern.search(content) is None, f"Potential secret found in {py_file}"


def test_no_hardcoded_demo_passwords_in_source() -> None:
    root = Path(__file__).resolve().parent.parent
    forbidden_passwords = (
        "Admin" + "123!",
        "Instructor" + "123!",
        "Student" + "123!",
    )
    targets: list[Path] = [
        root / "app.py",
        root / "README.md",
        root / ".env.example",
        root / ".streamlit" / "secrets.toml.example",
        *(root / "backend").rglob("*.py"),
        *(root / "frontend").rglob("*.py"),
        *(root / "ai").rglob("*.py"),
        *(root / "scripts").rglob("*.py"),
    ]
    for path in targets:
        content = path.read_text(encoding="utf-8")
        for secret in forbidden_passwords:
            assert secret not in content, f"Hardcoded password found in {path}"
