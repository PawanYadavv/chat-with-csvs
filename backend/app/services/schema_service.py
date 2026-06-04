"""
Schema extraction.

WHY THIS FILE EXISTS
--------------------
The whole "chat with data" idea (from our architecture) depends on giving the
LLM the SHAPE of the data, not the data itself. This service produces that
shape: for every column we record its name, type, how many values are
missing, and a few sample values.

Today the schema is returned to the frontend. Later, this same schema is what
we feed to the LLM so it can write correct pandas code.
"""

from typing import Any

import pandas as pd

from app.models.upload import ColumnSchema, TableSchema

# How many example values to capture per column.
_SAMPLE_SIZE = 3


def _to_native(value: Any) -> Any:
    """
    Convert a pandas/numpy scalar into a plain Python value so it can be
    turned into JSON. e.g. numpy.int64 -> int, numpy.float64 -> float.
    """
    if hasattr(value, "item"):       # numpy scalars expose .item()
        return value.item()
    return value


def extract_schema(table_id: str, df: pd.DataFrame) -> TableSchema:
    """Build a TableSchema describing every column of the DataFrame."""
    columns: list[ColumnSchema] = []

    for name in df.columns:
        series = df[name]

        # `notna()` is True where a value exists; summing the booleans counts them.
        non_null = int(series.notna().sum())
        null = int(series.isna().sum())

        # Take up to N distinct, non-missing example values.
        samples = [_to_native(v) for v in series.dropna().unique()[:_SAMPLE_SIZE]]

        columns.append(
            ColumnSchema(
                name=str(name),
                dtype=str(series.dtype),   # e.g. "int64", "float64", "object"
                non_null_count=non_null,
                null_count=null,
                sample_values=samples,
            )
        )

    return TableSchema(table_id=table_id, columns=columns)
