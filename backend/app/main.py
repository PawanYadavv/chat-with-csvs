"""
Application entry point.

WHY THIS FILE EXISTS
--------------------
This is where the FastAPI application is CREATED and ASSEMBLED. It:
  1. Configures logging.
  2. Creates the FastAPI app (with title/version for the docs page).
  3. Adds middleware (CORS, so the React frontend can call us).
  4. Includes the routers (plugs in each feature's endpoints).

It deliberately contains NO business logic — it only wires pieces together.
You run the app with:

    uvicorn app.main:app --reload

`app.main:app` means: in the module app/main.py, use the variable named `app`.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import routes_chat, routes_health, routes_upload
from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Startup/shutdown hook.

    Code before `yield` runs once when the server starts; code after runs on
    shutdown. We use it to set up logging at startup. Later this is also where
    we'd warm up resources (e.g. create the uploads directory).
    """
    configure_logging()
    logger = get_logger(__name__)
    settings = get_settings()
    logger.info("Starting %s (%s)", settings.app_name, settings.environment)
    yield
    logger.info("Shutting down %s", settings.app_name)


def create_app() -> FastAPI:
    """
    Build and configure the FastAPI application.

    Using a factory function (instead of a bare module-level app) keeps setup
    organized and makes it easy to create a fresh app in tests.
    """
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="Backend API for chatting with multiple CSV files.",
        lifespan=lifespan,
    )

    # CORS: browsers block cross-origin requests by default. This explicitly
    # allows our React frontend (listed in CORS_ORIGINS) to call the API.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Plug in feature routers.
    app.include_router(routes_health.router)
    app.include_router(routes_upload.router)
    app.include_router(routes_chat.router)

    return app


# The ASGI server (uvicorn) imports this `app` object.
app = create_app()
