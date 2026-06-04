"""
Application-wide logging setup.

WHY THIS FILE EXISTS
--------------------
In production you never use print(). You use the logging module so that:
  * Every log line has a timestamp, level, and source.
  * You can change verbosity (DEBUG/INFO/WARNING) from config, not code.
  * Logs can later be shipped to files or monitoring tools without code changes.

This module exposes one function, `configure_logging()`, that main.py calls
exactly once at startup.
"""

import logging

from app.core.config import get_settings


def configure_logging() -> None:
    """Configure the root logger based on the LOG_LEVEL setting."""
    settings = get_settings()

    logging.basicConfig(
        level=settings.log_level.upper(),
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Quiet down noisy third-party loggers so our own logs stay readable.
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """
    Return a named logger for a module.

    Usage in any file:
        from app.core.logging import get_logger
        logger = get_logger(__name__)
    """
    return logging.getLogger(name)
