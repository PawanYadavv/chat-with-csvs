"""
The query plan: the LLM's structured output.

WHY THIS FILE EXISTS
--------------------
This Pydantic model is the EXACT shape we force OpenAI to return. With
"structured outputs", we hand this model to the API and OpenAI guarantees the
response is valid JSON matching it.

This plan is the bridge between the LLM (which understands the question) and
the executor (which runs pandas). The plan says WHAT to compute; the executor
runs the matching pandas operation.

NOTE: the executor supports a FIXED set of operations (sum, count, average,
top_n). So `analysis_type` is constrained to those, and the LLM must also fill
in the column parameters each operation needs.
"""

from typing import Literal

from pydantic import BaseModel, Field


class QueryPlan(BaseModel):
    """A machine-readable plan for answering one question."""

    tables: list[str] = Field(
        description="The table_id(s) needed. Use the fewest required."
    )
    join_key: str | None = Field(
        description="Column to join multiple tables on (must exist in all of "
        "them). Null when only one table is used."
    )
    analysis_type: Literal["sum", "count", "average", "top_n"] = Field(
        description="The operation to run: 'sum', 'count', 'average', or 'top_n'."
    )
    value_column: str | None = Field(
        description="The numeric column to aggregate (for sum/average/top_n). "
        "Null for a plain row 'count'."
    )
    group_by: str | None = Field(
        description="Column to break the result down by (e.g. per category). "
        "Null to compute one overall value for the whole dataset."
    )
    n: int | None = Field(
        description="How many rows to return for 'top_n'. Null for other types."
    )
    chart_required: bool = Field(
        description="True if a chart communicates the answer better than text."
    )
    chart_type: Literal["line", "bar", "pie"] | None = Field(
        description="Which chart to draw when chart_required is true: 'line' for "
        "trends/ordered data, 'bar' for comparing categories, 'pie' for parts of "
        "a whole. Null when chart_required is false."
    )
