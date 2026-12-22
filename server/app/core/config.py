"""Settings. Each one is an environment variable with the same name, or a line in .env."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Required. Signs tokens and file links. Changing it signs everyone out and
    # turns off authenticator apps.
    SECRET_KEY: str = Field(min_length=32)
    DATABASE_URL: str = "sqlite+aiosqlite:///./data/likhta.db"
    # Addresses as people's browsers and phones see them.
    PUBLIC_URL: str = "http://localhost:5264"
    APP_URL: str = "http://localhost:3000"
    CORS_ORIGINS: str = "*"

    INSTANCE_NAME: str = "Likhta"
    ALLOW_SIGNUPS: bool = True

    DATA_DIR: Path = Path("./data")
    MAX_FILE_MB: int = 5120
    # Storage for each person. 0 means no limit.
    STORAGE_LIMIT_MB: int = 0

    ACCESS_TOKEN_MINUTES: int = 60
    SESSION_DAYS: int = 180

    # Without SMTP_HOST, emails are written to the server log instead.
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = ""
    SMTP_TLS: bool = False  # True for port 465. Other ports use STARTTLS.

    @property
    def has_email(self) -> bool:
        return bool(self.SMTP_HOST)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
