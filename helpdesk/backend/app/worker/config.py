from app.modules.analysis.intake.contracts import allowed_database, database_scope
"""Explicit test-runtime configuration, with no API/main-database fallback."""
import math
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import URL, create_engine
from sqlalchemy.engine import Engine

from app.platform.config import APP_ROOT
from app.platform.database import DatabaseConfig


class WorkerConfigurationError(ValueError):
    """A stable error category; never render credential-bearing validation input."""


def local_path(value: Path) -> Path:
    path = (APP_ROOT / value).resolve()
    local = (APP_ROOT / '.local').resolve()
    if path == local or not path.is_relative_to(local) or path.drive.upper() != 'D:':
        raise WorkerConfigurationError('WORKER_PATH_INVALID')
    return path


class WorkerConfig(BaseModel):
    model_config = ConfigDict(extra='forbid')

    db_config_file: Path = Field(repr=False)
    schema_name: str = Field(pattern=r'^(?:helpdesk_p5_test_[a-f0-9]{12}|helpdesk_intake_(?:it|restore)_20261129_01)$')
    runtime_dir: Path
    poll_seconds: float = Field(default=1, gt=0, le=60)
    lease_seconds: float = Field(default=120, ge=0.1, le=3600)
    heartbeat_seconds: float = Field(default=30, gt=0, le=600)
    max_attempts: int = Field(default=3, ge=1, le=10)
    retry_backoff_seconds: tuple[float, ...] = (5, 15, 45)
    batch_seconds: float = Field(default=5, gt=0)
    sla_scan_seconds: float = Field(default=60, gt=0)
    sla_enabled: bool = False
    sla_warning_minutes: int = Field(default=60, strict=True, ge=1, le=10080)
    resource_rescan_seconds: float = Field(default=30, gt=0)
    cpu_threads: int = Field(default=4, ge=1, le=32)
    max_iterations: int | None = Field(default=None, ge=1)
    analysis_enabled: bool = True
    dispatch_enabled: bool = False
    dispatch_commit_enabled: bool = False
    dispatch_max_retries: int = Field(default=2, ge=0, le=3)
    max_batch_size: int = Field(default=20, ge=1, le=20)

    @field_validator('db_config_file', 'runtime_dir')
    @classmethod
    def project_local_path(cls, value: Path) -> Path:
        return local_path(value)

    @model_validator(mode='after')
    def valid_timing(self) -> 'WorkerConfig':
        if self.dispatch_commit_enabled and not self.dispatch_enabled:
            raise WorkerConfigurationError('WORKER_DISPATCH_COMMIT_REQUIRES_DISPATCH')
        timings = (self.poll_seconds, self.lease_seconds, self.heartbeat_seconds,
                   self.batch_seconds, self.sla_scan_seconds, self.resource_rescan_seconds,
                   *self.retry_backoff_seconds)
        if not all(math.isfinite(value) and value > 0 for value in timings):
            raise WorkerConfigurationError('WORKER_TIMING_INVALID')
        if self.heartbeat_seconds >= self.lease_seconds / 2:
            raise WorkerConfigurationError('WORKER_HEARTBEAT_TOO_SLOW')
        if len(self.retry_backoff_seconds) < max(1, self.max_attempts - 1):
            raise WorkerConfigurationError('WORKER_BACKOFF_MISSING')
        return self

    @property
    def stop_file(self) -> Path:
        return self.runtime_dir / 'stop'


def read_config(path: Path) -> WorkerConfig:
    try:
        return WorkerConfig.model_validate_json(local_path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        raise WorkerConfigurationError('WORKER_CONFIG_INVALID') from None


def make_engine(config: WorkerConfig) -> Engine:
    try:
        db = DatabaseConfig.model_validate_json(config.db_config_file.read_text(encoding='utf-8'))
        if not allowed_database(db.host,db.port,db.database) or db.database != config.schema_name:
            raise WorkerConfigurationError('WORKER_DATABASE_INVALID')
        url = URL.create('mysql+pymysql', host=db.host, port=db.port, username=db.user,
                         password=db.password.get_secret_value(), database=db.database,
                         query={'charset': 'utf8mb4'})
        return create_engine(url, pool_size=4, max_overflow=0, pool_timeout=2,
                             pool_pre_ping=True, hide_parameters=True,
                             connect_args={'connect_timeout': 2, 'read_timeout': 2, 'write_timeout': 2,
                                           'init_command': "SET time_zone = '+00:00'"})
    except (OSError, ValueError):
        raise WorkerConfigurationError('WORKER_DATABASE_INVALID') from None


def verify_database(engine: Engine, config: WorkerConfig) -> None:
    if not allowed_database(engine.url.host,engine.url.port,engine.url.database) or engine.url.database!=config.schema_name:
        raise WorkerConfigurationError('WORKER_DATABASE_INVALID')
    with engine.connect() as connection:
        version, port, data, database = connection.exec_driver_sql(
            'SELECT @@version, @@port, @@datadir, DATABASE()').one()
        if version!='8.4.13' or database!=config.schema_name or port!=engine.url.port:
            raise WorkerConfigurationError('WORKER_SERVER_INVALID')
        scope = database_scope(engine.url.host, port, database)
        expected_data = Path(scope['datadir']) if scope else APP_ROOT/'.local/mysql-data'
        if Path(data).resolve() != expected_data.resolve():
            raise WorkerConfigurationError('WORKER_DATADIR_INVALID')
        expected_migration = scope['migration'] if scope else 'p4_002'
        if scope:
            basedir = connection.exec_driver_sql('SELECT @@basedir').scalar_one()
            if (Path(basedir)/'bin/mysqld.exe').resolve() != Path(scope['executable']).resolve():
                raise WorkerConfigurationError('WORKER_SERVER_BINARY_INVALID')
        if connection.exec_driver_sql('SELECT version_num FROM alembic_version').scalar_one() != expected_migration:
            raise WorkerConfigurationError('WORKER_SCHEMA_INVALID')

