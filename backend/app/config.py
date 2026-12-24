from functools import lru_cache
import os
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL

PROJECT_ROOT = Path(__file__).resolve().parents[2]
LOCAL_ENV_FILE = PROJECT_ROOT / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=LOCAL_ENV_FILE if os.getenv("APP_ENV", "development") == "development" else None,
        env_file_encoding="utf-8", env_ignore_empty=True, extra="ignore", hide_input_in_errors=True
    )

    app_env: Literal["development", "test", "production"] = "development"
    app_name: str = "StockFlow"
    db_host: str = "localhost"
    db_port: int = 3306
    db_user: str = "stockflow_user"
    db_password: str = Field(default="", repr=False)
    db_name: str = "stockflow"
    db_tls: bool = False
    db_ssl_ca: str | None = None
    jwt_secret: str | None = Field(default=None, repr=False)
    token_minutes: int = Field(default=60, ge=1, le=1440)
    allow_registration: bool = False
    cors_origins: list[str] = ["http://localhost:8000", "http://127.0.0.1:8000"]

    @property
    def database_url(self) -> URL:
        return URL.create(
            "mysql+pymysql",
            username=self.db_user,
            password=self.db_password,
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
            query={"charset": "utf8mb4"},
        )


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    if settings.app_env == "production":
        validate_production_settings(settings)
    return settings


def validate_production_settings(settings: Settings) -> None:
    if not all((settings.db_host, settings.db_user, settings.db_password, settings.db_name)):
        raise RuntimeError("Production MySQL settings are required")
    if not {"db_host", "db_user", "db_name"}.issubset(settings.model_fields_set):
        raise RuntimeError("Set DB_HOST, DB_USER and DB_NAME explicitly in production")
    if not settings.db_tls and not settings.db_host.lower().endswith(".railway.internal"):
        raise RuntimeError("DB_TLS must be enabled in production outside Railway private networking")
    key = settings.jwt_secret or ""
    if (len(key) < 32 or len(set(key)) < 8
            or any(word in key.lower() for word in ("replace", "change-me", "your-secret", "placeholder"))):
        raise RuntimeError("Configure a random JWT_SECRET of at least 32 characters")
    if settings.token_minutes > 60 or settings.allow_registration:
        raise RuntimeError("Production requires tokens of at most 60 minutes and registration disabled")
    for origin in settings.cors_origins:
        parsed = urlsplit(origin)
        if (parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password
                or parsed.path or parsed.query or parsed.fragment or "*" in origin):
            raise RuntimeError("Production CORS origins must be explicit HTTPS origins")


def require_database_password() -> None:
    if not get_settings().db_password:
        raise RuntimeError("DB_PASSWORD is missing. Configure it in the project root .env or process environment.")
