"""
Response shape for the /health endpoint.

WHY THIS FILE EXISTS
--------------------
A "model" is a typed contract for data leaving (or entering) the API.
Even though /health returns something simple, defining it as a Pydantic
model gives us:
  * Automatic validation: the response is guaranteed to match this shape.
  * Auto-generated API docs: FastAPI shows this schema at /docs.
  * A clear contract the frontend can rely on.

As we add /upload and /chat, each will get its own request/response models
in this `models/` folder.
"""

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """What GET /health returns."""

    status: str = Field(
        default="ok",
        description="Overall health indicator. 'ok' means the API is up.",
        examples=["ok"],
    )
    app_name: str = Field(
        description="Human-readable name of this service.",
        examples=["Chat-with-CSVs API"],
    )
    environment: str = Field(
        description="Which environment this instance is running in.",
        examples=["development"],
    )
