"""Phase 1 foundation tests: health endpoint, database connectivity, and APIClient."""

from __future__ import annotations

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from database import check_db_connection
from frontend.services.api_client import APIClient, APIClientError


def test_root_metadata(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["docs"] == "/docs"
    assert data["health"] == "/api/v1/health"


def test_health_endpoint_ok(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["database"] == "connected"


def test_database_connection_check(db_session: Session) -> None:
    assert check_db_connection(db_session) is True


def test_api_client_check_health_success() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/v1/health"
        return httpx.Response(200, json={"status": "ok", "database": "connected"})

    api = APIClient(base_url="http://testserver", transport=httpx.MockTransport(handler))
    result = api.check_health()
    assert result["status"] == "ok"
    assert result["database"] == "connected"


def test_api_client_check_health_connection_error() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("Connection refused")

    api = APIClient(base_url="http://testserver", transport=httpx.MockTransport(handler))
    with pytest.raises(APIClientError) as exc_info:
        api.check_health()
    assert "bağlanılamadı" in exc_info.value.message.lower()
