"""
The /health route.

WHY THIS FILE EXISTS
--------------------
This is the HTTP layer for the health check. Notice how THIN it is: it only
wires the URL to the service and declares the response type. No business logic
lives here.

A "router" is FastAPI's way of grouping related endpoints. Each feature gets
its own router file (routes_health.py now; routes_upload.py and routes_chat.py
later), and main.py plugs them all into the app. This keeps each file focused
and the app easy to navigate.
"""

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.models.health import HealthResponse
from app.services import health_service

# `tags` groups this endpoint under "Health" in the auto-generated /docs page.
router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Liveness check",
    description="Returns 'ok' if the API is running. Used by load balancers, "
    "Docker health checks, and uptime monitors.",
)
def health(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """
    Handle GET /health.

    `Depends(get_settings)` is FastAPI dependency injection: it hands us the
    cached Settings object. We pass it to the service, which does the actual
    work and returns a typed HealthResponse.
    """
    return health_service.get_health(settings)
