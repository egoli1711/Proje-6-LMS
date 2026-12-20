"""Central application configuration loaded from environment variables."""

from __future__ import annotations

from functools import lru_cache
import secrets
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "AI-Powered LMS API"
    app_version: str = "1.0.0"
    app_env: str = "development"
    api_v1_prefix: str = "/api/v1"

    # Database
    database_url: str = "sqlite:///./lms.db"

    # Security / JWT (auto-generated ephemeral key when not set via .env)
    jwt_secret_key: str = Field(default_factory=lambda: secrets.token_urlsafe(32))
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # AI Configuration
    gemini_api_key: str = ""
    groq_api_key: str = ""
    ai_provider: str = "gemini"
    ai_model: str = ""
    gemini_model: str = "gemini-2.0-flash"
    groq_model: str = "llama-3.3-70b-versatile"
    ai_timeout_seconds: int = 30

    # Networking
    backend_url: str = "http://127.0.0.1:8000"
    cors_origins: Annotated[list[str], NoDecode] = [
        "http://localhost:8501",
        "http://127.0.0.1:8501",
    ]

    # Rate Limiting
    rate_limit_enabled: bool = True
    login_rate_limit_max: int = 10
    login_rate_limit_window_seconds: int = 60
    ai_rate_limit_max: int = 30
    ai_rate_limit_window_seconds: int = 60

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return list(value)

    @field_validator("ai_provider", mode="before")
    @classmethod
    def normalize_ai_provider(cls, value: str) -> str:
        return (value or "gemini").strip().lower()

    def get_provider_model(self, provider: str) -> str:
        """Return configured model name for the given AI provider."""
        provider_name = provider.lower()
        if (
            self.ai_model
            and self.ai_model != "configure_supported_model"
            and provider_name == self.ai_provider
        ):
            return self.ai_model
        if provider_name == "groq":
            return self.groq_model
        return self.gemini_model

    def is_provider_configured(self, provider: str) -> bool:
        """Check whether an API key is configured for the provider."""
        provider_name = provider.lower()
        if provider_name == "gemini":
            return bool(self.gemini_api_key and self.gemini_api_key != "your_gemini_api_key")
        if provider_name == "groq":
            return bool(self.groq_api_key and self.groq_api_key != "your_groq_api_key")
        return False


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
