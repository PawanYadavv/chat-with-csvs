"""
Plotly chart generation.

WHY THIS FILE EXISTS
--------------------
When a question is better answered visually, this service turns an
AnalysisResult (our normalized numbers) into a "Plotly figure" — a plain
JSON object the frontend's Plotly.js library can draw directly.

Pipeline position:
    AnalysisResult  -->  [ chart_builder.build() ]  -->  ChartPayload (plotly_json)

A Plotly figure is always two parts:
    {
      "data":   [ ... one or more "traces" (the actual points/bars) ... ],
      "layout": { ... titles, axes, styling ... }
    }
We emit that JSON by hand (no plotly Python dependency needed) because the
shape is simple and it makes exactly what the frontend receives explicit.

Supported chart types: line, bar, pie.
"""

from typing import Any

from app.models.analysis import AnalysisResult
from app.models.chat import ChartPayload

SUPPORTED = {"line", "bar", "pie"}


class ChartError(RuntimeError):
    """Raised when a chart cannot be built from the given result/type."""


def build(result: AnalysisResult, chart_type: str) -> ChartPayload:
    """Turn an AnalysisResult into a Plotly figure of the requested type."""
    if chart_type not in SUPPORTED:
        raise ChartError(f"Unsupported chart_type: {chart_type!r}")

    labels, values, x_title, y_title = _extract_xy(result)
    title = result.description

    if chart_type == "bar":
        figure = _bar(labels, values, title, x_title, y_title)
    elif chart_type == "line":
        figure = _line(labels, values, title, x_title, y_title)
    else:  # pie
        figure = _pie(labels, values, title)

    return ChartPayload(type=chart_type, plotly_json=figure)


# ---------------------------------------------------------------------------
# Pull the x (labels) and y (values) out of the normalized result
# ---------------------------------------------------------------------------

def _extract_xy(result: AnalysisResult):
    """
    Most chartable results are a two-column table [label, value]
    (e.g. ['Apple', 4.5]). A scalar result becomes a single labeled value.
    """
    # Single-number result -> one bar/slice.
    if result.scalar is not None and len(result.columns) == 1:
        return [result.analysis_type], [result.scalar], "metric", result.columns[0]

    if len(result.columns) < 2:
        raise ChartError("Result has no chartable (label, value) columns.")

    labels = [_label(row[0]) for row in result.rows]   # first column = categories
    values = [row[1] for row in result.rows]           # second column = numbers
    return labels, values, result.columns[0], result.columns[1]


def _label(value: Any) -> str:
    """Axis/pie labels must be strings (categories), so coerce them."""
    return "" if value is None else str(value)


# ---------------------------------------------------------------------------
# The three figure builders (each returns a plain dict = Plotly JSON)
# ---------------------------------------------------------------------------

def _bar(labels, values, title, x_title, y_title) -> dict[str, Any]:
    """Bar chart: compare a value across categories."""
    return {
        "data": [{"type": "bar", "x": labels, "y": values}],
        "layout": {
            "title": {"text": title},
            "xaxis": {"title": {"text": x_title}},
            "yaxis": {"title": {"text": y_title}},
        },
    }


def _line(labels, values, title, x_title, y_title) -> dict[str, Any]:
    """Line chart: show a trend/ordered sequence. (Plotly's 'scatter' + lines.)"""
    return {
        "data": [
            {"type": "scatter", "mode": "lines+markers", "x": labels, "y": values}
        ],
        "layout": {
            "title": {"text": title},
            "xaxis": {"title": {"text": x_title}},
            "yaxis": {"title": {"text": y_title}},
        },
    }


def _pie(labels, values, title) -> dict[str, Any]:
    """Pie chart: each category's share of the whole."""
    return {
        "data": [{"type": "pie", "labels": labels, "values": values}],
        "layout": {"title": {"text": title}},
    }
