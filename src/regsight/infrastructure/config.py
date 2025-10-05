"""Application configuration using Pydantic settings."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Database
    database_url: str = 'mysql+pymysql://regsight:password@localhost/regsight_watcher'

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
