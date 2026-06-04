"""
The analysis result: what the executor produces.

WHY THIS FILE EXISTS
--------------------
The executor runs pandas and gets back either a single number (e.g. a total)
or a small table (e.g. one row per group). We normalize BOTH into one uniform,
JSON-friendly shape so the next phase (response builder / chart) doesn't care
which it was.

  * scalar  -> set when the result is a single number (e.g. total = 21).
  * columns/rows -> a tiny table form that works for every result, so a chart
    or summary can be built from it consistently.
"""

from typing import Any

from pydantic import BaseModel, Field


class AnalysisResult(BaseModel):
    """A pandas computation result, normalized for transport."""

    analysis_type: str = Field(description="Which operation produced this.")
    description: str = Field(
        description="Plain-language note of what was computed (for transparency)."
    )
    columns: list[str] = Field(description="Header names of the result table.")
    rows: list[list[Any]] = Field(description="Result rows, aligned to columns.")
    row_count: int = Field(description="Number of rows in the result.")
    scalar: int | float | None = Field(
        default=None,
        description="The single value, when the result is one number.",
    )
