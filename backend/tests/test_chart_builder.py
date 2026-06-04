"""
Unit tests for the Plotly chart builder.

We feed it a normalized AnalysisResult and check the emitted Plotly JSON has
the right trace type and the x/y (or labels/values) wired correctly.
"""

import pytest

from app.models.analysis import AnalysisResult
from app.services import chart_builder


def _result():
    return AnalysisResult(
        analysis_type="top_n",
        description="Top products by rating",
        columns=["name", "rating"],
        rows=[["Apple", 4.5], ["Banana", 3.0]],
        row_count=2,
    )


def test_bar_chart_maps_columns_to_xy():
    payload = chart_builder.build(_result(), "bar")
    assert payload.type == "bar"
    trace = payload.plotly_json["data"][0]
    assert trace["type"] == "bar"
    assert trace["x"] == ["Apple", "Banana"]
    assert trace["y"] == [4.5, 3.0]


def test_line_chart_uses_scatter_with_lines():
    trace = chart_builder.build(_result(), "line").plotly_json["data"][0]
    assert trace["type"] == "scatter"
    assert trace["mode"] == "lines+markers"


def test_pie_chart_uses_labels_and_values():
    trace = chart_builder.build(_result(), "pie").plotly_json["data"][0]
    assert trace["type"] == "pie"
    assert trace["labels"] == ["Apple", "Banana"]
    assert trace["values"] == [4.5, 3.0]


def test_unsupported_chart_type_raises():
    with pytest.raises(chart_builder.ChartError):
        chart_builder.build(_result(), "scatter3d")
