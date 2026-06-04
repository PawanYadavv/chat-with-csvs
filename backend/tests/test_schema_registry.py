"""
Unit tests for the SchemaRegistry helper methods.

These test the store directly (no HTTP), proving get_table / get_schema /
get_all_schemas behave correctly — including the not-found case.
"""

import pandas as pd
import pytest

from app.store.schema_registry import SchemaRegistry, TableNotFoundError


def _make_df():
    return pd.DataFrame({"region": ["North", "South"], "revenue": [1200, 950]})


def test_register_then_get_table_and_schema():
    registry = SchemaRegistry()
    session = registry.new_session()

    record = registry.register(session, "sales_2024.csv", _make_df())
    assert record.table_id == "sales_2024"

    # get_table returns the actual DataFrame
    df = registry.get_table(session, "sales_2024")
    assert list(df.columns) == ["region", "revenue"]
    assert len(df) == 2

    # get_schema returns the stored schema for that table
    schema = registry.get_schema(session, "sales_2024")
    assert schema.table_id == "sales_2024"
    assert {c.name for c in schema.columns} == {"region", "revenue"}


def test_get_all_schemas_returns_every_table():
    registry = SchemaRegistry()
    session = registry.new_session()
    registry.register(session, "sales.csv", _make_df())
    registry.register(session, "regions.csv", _make_df())

    all_schemas = registry.get_all_schemas(session)
    assert set(all_schemas.keys()) == {"sales", "regions"}


def test_missing_table_raises():
    registry = SchemaRegistry()
    session = registry.new_session()
    with pytest.raises(TableNotFoundError):
        registry.get_table(session, "does_not_exist")
