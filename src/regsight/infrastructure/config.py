"""Application configuration using Pydantic settings."""

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Database (supports both MySQL and PostgreSQL)
    # Local dev (MySQL): mysql+pymysql://user:pass@host/db
    # Production (PostgreSQL): postgresql://user:pass@host/db or postgres://user:pass@host/db
    database_url: str = 'mysql+pymysql://regsight:password@localhost/regsight_watcher'

    @field_validator('database_url')
    @classmethod
    def normalize_database_url(cls, v: str) -> str:
        """Normalize database URL for SQLAlchemy compatibility.

        DigitalOcean provides postgres:// URLs, but SQLAlchemy requires postgresql://
        Also ensures proper driver specification.
        """
        # Convert postgres:// to postgresql://
        if v.startswith('postgres://'):
            v = v.replace('postgres://', 'postgresql://', 1)

        # If PostgreSQL URL doesn't have a driver, add psycopg2
        if v.startswith('postgresql://') and '+' not in v.split('://')[0]:
            v = v.replace('postgresql://', 'postgresql+psycopg2://', 1)

        return v

    # Storage
    storage_path: str = './storage/snapshots'

    # Scheduler
    scheduler_enabled: bool = True
    scheduler_hour: int = 2  # 2 AM UTC
    scheduler_timezone: str = 'UTC'

    # Security
    secret_key: str
    bcrypt_rounds: int = 12

    # Logging
    log_level: str = 'INFO'
    log_format: str = 'json'

    # External services
    request_timeout: int = 30
    user_agent: str = 'RegSight-Watcher/3.0'

    model_config = SettingsConfigDict(
        env_file='.env', env_file_encoding='utf-8', case_sensitive=False
    )


settings = Settings()
