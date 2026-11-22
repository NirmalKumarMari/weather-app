"""Application settings.

Design decision: all configuration comes from environment variables (or a .env
file) via pydantic-settings, so secrets such as the YouTube key never live in
source code. We look for .env both in backend/ and in the project root so the
app works no matter which folder you start it from.
"""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(ROOT_DIR / ".env", BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    youtube_api_key: str = ""
    database_url: str = f"sqlite:///{BACKEND_DIR / 'weather.db'}"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    http_timeout: float = 10.0

    # Identifies this app to Nominatim, as its usage policy requires.
    # Deliberately generic: no personal email.
    user_agent: str = "weather-app-assessment"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
