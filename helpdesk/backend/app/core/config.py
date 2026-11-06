"""Local configuration; paths do not depend on the shell working directory."""
from pathlib import Path

from pydantic import field_validator, SecretStr, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

APP_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="HELPDESK_", env_file=APP_ROOT / ".env",
        env_file_encoding="utf-8", extra="ignore",
    )
    jwt_secret: SecretStr | None = None
    access_token_minutes: int = Field(default=30, ge=1, le=120)
    idempotency_retention_hours: int = Field(default=24, ge=1, le=168)
    db_config_file: Path = Path(".local/db.json")
    cors_origins: list[str] = ["http://127.0.0.1:5173", "http://localhost:5173"]

    @field_validator("cors_origins")
    @classmethod
    def explicit_origins(cls, origins: list[str]) -> list[str]:
        # Credentials are not needed for the health-only scaffold.
        from urllib.parse import urlsplit
        for origin in origins:
            url = urlsplit(origin)
            if url.scheme not in {"http", "https"} or not url.netloc or url.path or url.query or url.fragment or url.username:
                raise ValueError("CORS origins must be explicit HTTP(S) origins without a path")
        return origins

    @property
    def db_config_path(self) -> Path:
        return APP_ROOT / self.db_config_file

