"""
OpenAI client wrapper.

WHY THIS FILE EXISTS
--------------------
All OpenAI access goes through this one place. Benefits:
  * The API key is read from settings, never hard-coded.
  * Lazy + cached: the client is created on first use, not at import time, so
    the app still boots (and /health, /upload work) even with no key set.
  * Isolation: if we ever switch providers, only this file changes.
"""

from functools import lru_cache

from openai import OpenAI

from app.core.config import get_settings


class MissingAPIKeyError(RuntimeError):
    """Raised when an OpenAI call is attempted but no API key is configured."""


@lru_cache
def get_openai_client() -> OpenAI:
    """
    Return a cached OpenAI client built from settings.

    Raises MissingAPIKeyError (not at import, but when first actually needed)
    if OPENAI_API_KEY is absent — giving a clear, actionable message.
    """
    settings = get_settings()
    if not settings.openai_api_key:
        raise MissingAPIKeyError(
            "OPENAI_API_KEY is not set. Add it to your .env to enable LLM planning."
        )
    return OpenAI(api_key=settings.openai_api_key)
