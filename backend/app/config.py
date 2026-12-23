from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env", env_file_encoding="utf-8",
        env_ignore_empty=True, extra="ignore"
    )

    app_name: str = "StockFlow"
    db_host: str = "localhost"
    db_port: int = 3306
    db_user: str = "stockflow_user"
    db_password: str = ""
    db_name: str = "stockflow"
    jwt_secret: str | None = None
    token_minutes: int = 60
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
    return Settings()


def require_database_password() -> None:
    if not get_settings().db_password:
        raise RuntimeError("DB_PASSWORD is missing. Configure it in the project root .env or process environment.")
