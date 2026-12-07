from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, SecretStr, field_validator, model_validator

DEVELOPMENT_SECRET = "development-only-secret-change-before-deployment"
DEVELOPMENT_DATABASE = "postgresql+psycopg://apphealth:apphealth@localhost:5432/apphealth"


def normalize_database_url(value: str) -> str:
    """Select the installed psycopg 3 driver without decoding URL credentials."""
    for scheme in ("postgres://", "postgresql://"):
        if value.startswith(scheme):
            return "postgresql+psycopg://" + value[len(scheme):]
    return value


class Settings(BaseSettings):
    app_name: str = "AppHealth API"
    app_version: str = "0.1.0"
    environment: Literal["development", "test", "staging", "production"] = "development"
    time_zone: str = "Asia/Bangkok"
    api_v1_prefix: str = "/api/v1"
    database_url: str = Field(default=DEVELOPMENT_DATABASE, repr=False)
    secret_key: str = Field(default=DEVELOPMENT_SECRET, repr=False)
    db_connect_timeout_seconds: int = Field(default=5, ge=1, le=30)
    jwt_algorithm: str = "HS256"
    jwt_issuer: str = "apphealth-api"
    jwt_audience: str = "apphealth-android"
    access_token_minutes: int = 30
    refresh_token_days: int = 30
    google_web_client_id: str | None = None
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    groq_api_key: SecretStr | None = None
    groq_model: str = "qwen/qwen3.8-27b"
    groq_vision_model: str | None = None
    gemini_api_key: SecretStr | None = None
    max_image_size_mb: int = Field(default=8, ge=1, le=20)
    food_media_dir: str = "./media/food"
    smtp_host: str | None = None
    smtp_port: int = Field(default=587, ge=1, le=65535)
    smtp_username: str | None = None
    smtp_password: SecretStr | None = None
    smtp_from_email: str | None = None
    smtp_starttls: bool = True
    mail_provider: Literal["smtp", "resend"] = "smtp"
    mail_from_email: str | None = None
    resend_api_key: SecretStr | None = None
    auth_requests_per_minute: int = Field(default=30, ge=1, le=300)
    ai_requests_per_minute: int = Field(default=5, ge=1, le=60)
    api_concurrency_limit: int = Field(default=32, ge=8, le=128)
    maintenance_mode: bool = False
    password_reset_minutes: int = Field(default=15, ge=5, le=60)
    password_reset_cooldown_seconds: int = Field(default=60, ge=0, le=3600)
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    @field_validator("database_url")
    @classmethod
    def database_driver(cls, value: str) -> str:
        return normalize_database_url(value)

    @model_validator(mode="after")
    def production_configuration(self):
        if self.environment in {"production", "staging"}:
            if self.secret_key == DEVELOPMENT_SECRET or len(self.secret_key.strip()) < 32:
                raise ValueError("Set SECRET_KEY to a separately generated secret of at least 32 characters")
            if not self.database_url.startswith("postgresql+psycopg://") or self.database_url == DEVELOPMENT_DATABASE:
                raise ValueError("Set DATABASE_URL to the deployment PostgreSQL database")
            if not Path(self.food_media_dir).is_absolute():
                raise ValueError("Set FOOD_MEDIA_DIR to the absolute persistent-volume path")
            for origin in self.cors_origins:
                parsed = urlsplit(origin)
                if (parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password
                        or parsed.path or parsed.query or parsed.fragment or "*" in origin):
                    raise ValueError("Production CORS_ORIGINS must contain exact HTTPS origins")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
