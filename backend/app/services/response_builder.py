"""
Response builder.

WHY THIS FILE EXISTS
--------------------
The executor produced raw numbers (AnalysisResult). The frontend wants a
finished answer: a human sentence, and a chart when one was requested. This
service assembles the final ChatResponse.

Pipeline position (the last step):
    AnalysisResult + QueryPlan  -->  [ response_builder ]  -->  ChatResponse

The natural-language text here is built from a TEMPLATE (deterministic, free,
instant). A production system could optionally make a second, cheap LLM call to
phrase it more naturally — but the numbers always come from pandas, never the LLM.
"""

from app.core.logging import get_logger
from app.models.analysis import AnalysisResult
from app.models.chat import ChatMeta, ChatResponse
from app.models.plan import QueryPlan
from app.services import chart_builder
from app.services.chart_builder import ChartError

logger = get_logger(__name__)

_PREVIEW_ROWS = 5


def build(message: str, plan: QueryPlan, result: AnalysisResult) -> ChatResponse:
    """Combine the result into a text answer plus an optional chart."""
    text = _summarize(result)

    # Build a chart only if the plan asked for one AND named a type.
    chart = None
    if plan.chart_required and plan.chart_type:
        try:
            chart = chart_builder.build(result, plan.chart_type)
        except ChartError as exc:
            # A chart failure should not sink the whole answer — fall back to text.
            logger.warning("Chart build failed, returning text only: %s", exc)

    response_type = "both" if chart else "text"

    return ChatResponse(
        response_type=response_type,
        text=text,
        chart=chart,
        meta=ChatMeta(
            received_message=message,
            table_ids=plan.tables,
            analysis_type=plan.analysis_type,
            note=result.description,
        ),
    )


def _summarize(result: AnalysisResult) -> str:
    """Turn the numbers into a short, human-readable sentence."""
    sentence = result.description[:1].upper() + result.description[1:]

    # Single-number answer (e.g. a total or overall average).
    if result.scalar is not None:
        return f"{sentence} The value is {_fmt(result.scalar)}."

    # Tabular answer (one value per group) — preview the first few rows.
    preview = ", ".join(
        f"{label}: {_fmt(value)}" for label, value in result.rows[:_PREVIEW_ROWS]
    )
    suffix = (
        "" if result.row_count <= _PREVIEW_ROWS
        else f" (showing first {_PREVIEW_ROWS} of {result.row_count})"
    )
    return f"{sentence}{suffix} {preview}."


def _fmt(value) -> str:
    """Format numbers with thousands separators; whole floats drop the '.0'."""
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, int):
        return f"{value:,}"
    if isinstance(value, float):
        return f"{int(value):,}" if value.is_integer() else f"{value:,.2f}"
    return str(value)
