"""Health check endpoint verifying API and database readiness."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from backend.core.config import get_settings
from database import check_db_connection, get_db

router = APIRouter(tags=["Health"])


@router.get("/health", summary="Check API and database health")
def health_check(db: Session = Depends(get_db)) -> JSONResponse:
    """Return service health status including live database connectivity."""
    settings = get_settings()
    db_ok = check_db_connection(db)
    payload = {
        "status": "ok" if db_ok else "degraded",
        "app": settings.app_name,
        "version": settings.app_version,
        "app_env": settings.app_env,
        "database": "connected" if db_ok else "disconnected",
    }
    code = status.HTTP_200_OK if db_ok else status.HTTP_503_SERVICE_UNAVAILABLE
    return JSONResponse(status_code=code, content=payload)
