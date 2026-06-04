"""
Business logic for the health check.

WHY THIS FILE EXISTS
--------------------
You might think "a health check is too small to need a service." True today.
But we build the layering now so the PATTERN is established before the real
features arrive. The rule we follow everywhere:

    Routers handle HTTP.  Services handle logic.

Right now the logic is trivial (report status + config). Later, a real
health check might also verify the OpenAI key is set or that the upload
directory is writable — that logic would live HERE, not in the router.
"""

from app.core.config import Settings
from app.models.health import HealthResponse


def get_health(settings: Settings) -> HealthResponse:
    """
    Build the health status object.

    Takes settings as an argument (dependency injection) rather than importing
    them directly, which makes this function trivial to unit-test with fake
    settings.
    """
    return HealthResponse(
        status="ok",
        app_name=settings.app_name,
        environment=settings.environment,
    )
