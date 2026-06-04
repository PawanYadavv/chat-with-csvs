"""
Request/response shapes for the /chat endpoint.

WHY THIS FILE EXISTS
--------------------
This is the CONTRACT for the conversation feature. We design it now, while the
response is still a mock, so the frontend can be built against a stable shape.
When we plug in OpenAI later, these models do NOT change — only the service
that fills them in does.

The response shape matches the architecture we designed: every answer can be
text, a chart, or both, plus a `meta` block for transparency/debugging.
"""

from typing import Any, Literal

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """What the frontend sends to ask a question."""

    session_id: str = Field(
        description="Identifies which uploaded files to analyze. "
        "Comes from the /upload response."
    )
    message: str = Field(description="The user's natural-language question.")
    table_ids: list[str] | None = Field(
        default=None,
        description="Optional: limit the analysis to specific tables. "
        "If omitted, all tables in the session are considered.",
    )


class ChartPayload(BaseModel):
    """A chart the frontend should render (empty for now)."""

    type: str = Field(description="Chart kind, e.g. 'bar', 'line'.")
    plotly_json: dict[str, Any] = Field(
        description="Plotly figure spec (data + layout) the frontend draws."
    )


class ChatMeta(BaseModel):
    """Transparency block: how the answer was produced."""

    received_message: str = Field(description="Echo of the question we processed.")
    table_ids: list[str] | None = Field(
        default=None, description="Which tables this answer considered."
    )
    analysis_type: str | None = Field(
        default=None, description="The operation the executor ran (sum, top_n, ...)."
    )
    note: str = Field(description="Human-readable note about how this was generated.")


class ChatResponse(BaseModel):
    """The answer returned to the frontend."""

    response_type: Literal["text", "chart", "both"] = Field(
        description="Tells the frontend what to render."
    )
    text: str | None = Field(
        default=None, description="Natural-language answer, when applicable."
    )
    chart: ChartPayload | None = Field(
        default=None, description="Chart to draw, when applicable."
    )
    meta: ChatMeta
