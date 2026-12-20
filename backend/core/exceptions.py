"""Custom application exceptions and FastAPI error handlers."""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


class AppException(Exception):
    """Base application exception mapped to a consistent HTTP response."""

    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        error_code: str = "APP_ERROR",
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code


class BadRequestError(AppException):
    def __init__(self, message: str = "Bad request", error_code: str = "BAD_REQUEST") -> None:
        super().__init__(message, status.HTTP_400_BAD_REQUEST, error_code)


class UnauthorizedError(AppException):
    def __init__(self, message: str = "Authentication required", error_code: str = "UNAUTHORIZED") -> None:
        super().__init__(message, status.HTTP_401_UNAUTHORIZED, error_code)


class ForbiddenError(AppException):
    def __init__(self, message: str = "Insufficient permissions", error_code: str = "FORBIDDEN") -> None:
        super().__init__(message, status.HTTP_403_FORBIDDEN, error_code)


class NotFoundError(AppException):
    def __init__(self, message: str = "Resource not found", error_code: str = "NOT_FOUND") -> None:
        super().__init__(message, status.HTTP_404_NOT_FOUND, error_code)


class ConflictError(AppException):
    def __init__(self, message: str = "Resource conflict", error_code: str = "CONFLICT") -> None:
        super().__init__(message, status.HTTP_409_CONFLICT, error_code)


class RateLimitError(AppException):
    def __init__(
        self,
        message: str = "Too many requests. Please try again later.",
        error_code: str = "RATE_LIMIT_EXCEEDED",
    ) -> None:
        super().__init__(message, status.HTTP_429_TOO_MANY_REQUESTS, error_code)


class AIServiceError(AppException):
    def __init__(
        self,
        message: str = "AI service is currently unavailable.",
        status_code: int = status.HTTP_503_SERVICE_UNAVAILABLE,
        error_code: str = "AI_SERVICE_ERROR",
    ) -> None:
        super().__init__(message, status_code, error_code)


def register_exception_handlers(app: FastAPI) -> None:
    """Attach standardized JSON error handlers without leaking stack traces."""

    @app.exception_handler(AppException)
    async def app_exception_handler(_request: Request, exc: AppException) -> JSONResponse:
        headers = {"WWW-Authenticate": "Bearer"} if exc.status_code == status.HTTP_401_UNAUTHORIZED else None
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message, "error_code": exc.error_code},
            headers=headers,
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server error: %s", type(exc).__name__)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Internal server error", "error_code": "INTERNAL_ERROR"},
        )
