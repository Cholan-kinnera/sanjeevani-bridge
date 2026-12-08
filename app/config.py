"""Runtime settings, read from environment variables (see .env.example)."""

from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    gemini_api_key: SecretStr = SecretStr("")
    gemini_model: str = "gemini-3.6-flash"
    gemini_timeout_s: float = 15.0

    max_text_chars: int = 4000
    max_image_bytes: int = 8 * 1024 * 1024
    max_audio_bytes: int = 4 * 1024 * 1024
    image_max_side_px: int = 1280

    rate_limit_per_minute: int = 10


@lru_cache
def get_settings() -> Settings:
    return Settings()
