"""
Unit tests for the data cleaning service.

Each test targets one cleaning responsibility.
"""

import numpy as np
import pandas as pd

from app.services import data_cleaner


def test_normalizes_column_names():
    df = pd.DataFrame({" Total Revenue ($) ": [1], "Region Name": ["North"]})
    cleaned, report = data_cleaner.clean(df)
    assert list(cleaned.columns) == ["total_revenue", "region_name"]
    assert report.columns_renamed[" Total Revenue ($) "] == "total_revenue"


def test_removes_duplicate_rows():
    df = pd.DataFrame({"a": [1, 1, 2], "b": ["x", "x", "y"]})
    cleaned, report = data_cleaner.clean(df)
    assert len(cleaned) == 2
    assert report.duplicates_removed == 1


def test_converts_date_columns():
    df = pd.DataFrame({"order_date": ["2024-01-01", "2024-02-15", "2024-03-20"]})
    cleaned, report = data_cleaner.clean(df)
    assert pd.api.types.is_datetime64_any_dtype(cleaned["order_date"])
    assert "order_date" in report.date_columns_converted


def test_does_not_convert_numeric_id_columns():
    # All-digit text should NOT be mistaken for dates.
    df = pd.DataFrame({"product_id": ["1001", "1002", "1003"]})
    cleaned, report = data_cleaner.clean(df)
    assert "product_id" not in report.date_columns_converted


def test_fills_missing_numeric_with_median_and_text_with_unknown():
    df = pd.DataFrame({
        "price": [10.0, np.nan, 30.0],     # median of [10, 30] = 20
        "city": ["NY", None, "LA"],
    })
    cleaned, report = data_cleaner.clean(df)
    assert cleaned["price"].tolist() == [10.0, 20.0, 30.0]
    assert cleaned["city"].tolist() == ["NY", "Unknown", "LA"]
    assert report.missing_values_filled == 2
