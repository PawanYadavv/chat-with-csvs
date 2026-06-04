"""
Request/response shapes for the /upload endpoint.

WHY THIS FILE EXISTS
--------------------
These Pydantic models are the CONTRACT for what the upload endpoint returns.
The frontend reads these exact fields. Defining them as models gives us
automatic validation and auto-generated docs at /docs.

The final response looks like:
    {
      "session_id": "....",
      "tables":  [ TableSummary, ... ],   # one short summary per file
      "schema":  { table_id: TableSchema } # detailed columns per file
    }
"""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.cleaning import CleaningReport


class ColumnSchema(BaseModel):
    """Metadata about a single column in a CSV."""

    name: str = Field(description="Column header from the CSV.")
    dtype: str = Field(description="Pandas-inferred data type, e.g. int64, object.")
    non_null_count: int = Field(description="How many rows have a value.")
    null_count: int = Field(description="How many rows are missing a value.")
    sample_values: list[Any] = Field(
        description="A few example values to show what the column contains."
    )


class TableSchema(BaseModel):
    """Full schema for one uploaded table (its list of columns)."""

    table_id: str = Field(description="Stable id used to reference this table.")
    columns: list[ColumnSchema]


class TableSummary(BaseModel):
    """A short overview of one uploaded table (no per-column detail)."""

    table_id: str
    filename: str
    row_count: int
    column_count: int
    columns: list[str] = Field(description="Just the column names, in order.")
    cleaning_report: CleaningReport = Field(
        description="What the cleaner changed for this table."
    )


class UploadResponse(BaseModel):
    """Top-level response for POST /upload."""

    # populate_by_name lets us set the field by its Python name (`schemas`)
    # while it serializes to the JSON key "schema" (via the alias below).
    model_config = ConfigDict(populate_by_name=True)

    session_id: str = Field(description="Groups these files for later querying.")
    tables: list[TableSummary]

    # The assignment asks for a top-level "schema" key. We can't name a Python
    # field literally `schema` (it shadows a BaseModel attribute), so we name
    # it `schemas` and alias it to "schema" in the JSON output.
    schemas: dict[str, TableSchema] = Field(
        alias="schema",
        description="Detailed schema for each table, keyed by table_id.",
    )
