"""
The cleaning report: what the cleaner changed.

WHY THIS FILE EXISTS
--------------------
Cleaning silently changes data, which can confuse users ("why is my total
different?"). Returning a report makes every change VISIBLE and auditable —
a small touch that builds trust and helps debugging.
"""

from pydantic import BaseModel, Field


class CleaningReport(BaseModel):
    """A summary of the transformations applied to one uploaded table."""

    original_rows: int = Field(description="Row count before cleaning.")
    original_columns: int = Field(description="Column count before cleaning.")
    duplicates_removed: int = Field(description="Number of duplicate rows dropped.")
    missing_values_filled: int = Field(description="Number of blank cells filled.")
    columns_renamed: dict[str, str] = Field(
        description="Map of original column name -> normalized name."
    )
    date_columns_converted: list[str] = Field(
        description="Columns detected and converted to real dates."
    )
    final_rows: int = Field(description="Row count after cleaning.")
    final_columns: int = Field(description="Column count after cleaning.")
