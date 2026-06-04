"""
Centralized application configuration.

WHY THIS FILE EXISTS
--------------------
Every part of the app needs settings (app name, allowed CORS origins, the
OpenAI key later, etc.). Instead of scattering `os.getenv(...)` calls all over
the codebase, we read everything ONCE here into a single typed object.

Benefits:
  * Type-safe: pydantic validates and converts values (a string in .env
    becomes a real list/int/bool).
  * Single source of truth: change a default in one place.
  * Fails fast: if a required setting is missing, the app refuses to start
    instead of crashing later mid-request.
"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Absolute path to backend/.env, computed from THIS file's location:
#   config.py -> core -> app -> backend
# Using an absolute path means the .env is found no matter which directory
# uvicorn is launched from (a common cause of "key not set" errors).
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    """All application settings, loaded from environment variables / .env."""

    # --- Application ---
    app_name: str = "Chat-with-CSVs API"
    environment: str = "development"
    log_level: str = "INFO"

    # --- CORS ---
    # Stored as a comma-separated string in .env; exposed as a list below.
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # --- OpenAI ---
    openai_api_key: str | None = None
    # Model used for query planning. Must support structured outputs.
    openai_model: str = "gpt-4o-mini"

    # Tell pydantic-settings where to read values from.
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,      # absolute path -> works from any working dir
        env_file_encoding="utf-8",
        case_sensitive=False,   # CORS_ORIGINS in .env maps to cors_origins
        extra="ignore",         # ignore unrelated env vars instead of erroring
    )

    @property
    def cors_origins_list(self) -> list[str]:
        """Turn the comma-separated origins string into a clean list."""
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    """
    Return a single, cached Settings instance.

    `@lru_cache` ensures the .env file is read only once for the whole app,
    and lets FastAPI inject the same settings object everywhere via
    `Depends(get_settings)`.
    """
    return Settings()
