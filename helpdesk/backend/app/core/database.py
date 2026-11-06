"""Connectivity only. No schema creation or business queries in P0-03."""
import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, SecretStr
from sqlalchemy import URL, create_engine, text
from sqlalchemy.engine import Engine


class DatabaseConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    host: str
    port: int = Field(ge=1, le=65535)
    user: str
    password: SecretStr
    database: str


class Database:
    def __init__(self, config_path: Path):
        self.engine: Engine | None = None
        try:
            config = DatabaseConfig.model_validate(json.loads(config_path.read_text(encoding="utf-8")))
            url = URL.create(
                "mysql+pymysql", host=config.host, port=config.port,
                username=config.user, password=config.password.get_secret_value(),
                database=config.database, query={"charset": "utf8mb4"},
            )
            self.engine = create_engine(
                url, pool_pre_ping=True, pool_size=2, max_overflow=0, pool_timeout=2,
                connect_args={"connect_timeout": 2, "read_timeout": 2, "write_timeout": 2, "init_command": "SET time_zone = '+00:00'"},
                hide_parameters=True,
            )
        except (OSError, ValueError):
            # Health must remain callable even when local DB config is absent/invalid.
            # Never log validation errors containing credential input.
            pass

    def status(self) -> str:
        if self.engine is None:
            return "unconfigured"
        try:
            with self.engine.connect() as connection:
                return "up" if connection.execute(text("SELECT 1")).scalar_one() == 1 else "down"
        except Exception:
            # SQL/driver exception text can contain connection details.
            return "down"

    def close(self) -> None:
        if self.engine is not None:
            self.engine.dispose()

