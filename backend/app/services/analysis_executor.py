"""
Analysis executor.

WHY THIS FILE EXISTS
--------------------
This is the "hands" of the system. The LLM produced a QueryPlan (the "what");
this service performs the matching pandas operation on the REAL DataFrames
(the "how") and returns the actual numbers.

Pipeline position:
    QueryPlan  -->  [ analysis_executor.run() ]  -->  AnalysisResult

It supports a fixed, safe set of operations: sum, count, average, top_n.
No LLM-generated code is executed here — only our own vetted pandas calls,
selected by `analysis_type`. That is what makes this approach safe.
"""

import pandas as pd

from app.core.logging import get_logger
from app.models.analysis import AnalysisResult
from app.models.plan import QueryPlan
from app.store.schema_registry import SchemaRegistry

logger = get_logger(__name__)

DEFAULT_TOP_N = 5


class ExecutionError(RuntimeError):
    """Raised when a plan cannot be executed against the data."""


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def run(plan: QueryPlan, session_id: str, registry: SchemaRegistry) -> AnalysisResult:
    """Execute a QueryPlan and return the computed result."""
    df = _materialize(plan, session_id, registry)

    if plan.analysis_type == "sum":
        return _aggregate(df, plan, func="sum")
    if plan.analysis_type == "average":
        return _aggregate(df, plan, func="mean")
    if plan.analysis_type == "count":
        return _count(df, plan)
    if plan.analysis_type == "top_n":
        return _top_n(df, plan)

    raise ExecutionError(f"Unsupported analysis_type: {plan.analysis_type!r}")


# ---------------------------------------------------------------------------
# Step 1: build the DataFrame to analyze (fetch + optional join)
# ---------------------------------------------------------------------------

def _materialize(
    plan: QueryPlan, session_id: str, registry: SchemaRegistry
) -> pd.DataFrame:
    """Fetch the planned tables from the registry and join them if needed."""
    if not plan.tables:
        raise ExecutionError("Plan lists no tables.")

    # .copy() so our work (e.g. type coercion) never mutates the stored table.
    df = registry.get_table(session_id, plan.tables[0]).copy()

    # For each extra table, merge it onto the running DataFrame on the join key.
    for table_id in plan.tables[1:]:
        if not plan.join_key:
            raise ExecutionError("Multiple tables require a join_key.")
        other = registry.get_table(session_id, table_id)
        _require_columns(df, [plan.join_key], "the joined data")
        _require_columns(other, [plan.join_key], table_id)
        # how="inner": keep only rows whose join_key exists in BOTH tables.
        df = df.merge(other, on=plan.join_key, how="inner")

    return df


# ---------------------------------------------------------------------------
# Step 2: the four operations
# ---------------------------------------------------------------------------

def _aggregate(df: pd.DataFrame, plan: QueryPlan, func: str) -> AnalysisResult:
    """sum / average — optionally per group."""
    col = _require_value_column(plan)
    _require_columns(df, [col], "the data")

    # Coerce the column to numbers; non-numeric cells become NaN and are ignored
    # by sum()/mean(). This guards against a stray text value in a number column.
    values = pd.to_numeric(df[col], errors="coerce")

    if plan.group_by:
        _require_columns(df, [plan.group_by], "the data")
        # Group the numeric values by the group_by column, then sum/mean each group.
        grouped = values.groupby(df[plan.group_by]).agg(func)
        return _series_to_result(
            plan.analysis_type, grouped, plan.group_by, col,
            description=f"{func} of '{col}' grouped by '{plan.group_by}'.",
        )

    # No grouping: a single number over the whole column.
    scalar = _native(values.agg(func))
    return _scalar_result(
        plan.analysis_type, scalar,
        description=f"{func} of '{col}' over {len(df)} rows.",
    )


def _count(df: pd.DataFrame, plan: QueryPlan) -> AnalysisResult:
    """count — number of rows, optionally per group."""
    if plan.group_by:
        _require_columns(df, [plan.group_by], "the data")
        # .size() counts the rows in each group.
        counts = df.groupby(plan.group_by).size()
        return _series_to_result(
            "count", counts, plan.group_by, "count",
            description=f"Row count grouped by '{plan.group_by}'.",
        )

    # No grouping: total number of rows.
    return _scalar_result(
        "count", int(len(df)), description=f"Total row count = {len(df)}.",
    )


def _top_n(df: pd.DataFrame, plan: QueryPlan) -> AnalysisResult:
    """top_n — the highest-ranked entries by a numeric column."""
    col = _require_value_column(plan)
    _require_columns(df, [col], "the data")
    n = plan.n or DEFAULT_TOP_N
    values = pd.to_numeric(df[col], errors="coerce")

    if plan.group_by:
        _require_columns(df, [plan.group_by], "the data")
        # Average the value per group, sort highest first, keep the top n.
        ranked = (
            values.groupby(df[plan.group_by]).mean()
            .sort_values(ascending=False)
            .head(n)
        )
        return _series_to_result(
            "top_n", ranked, plan.group_by, col,
            description=f"Top {n} '{plan.group_by}' by average '{col}'.",
        )

    # No grouping: just the top n rows of the table, ranked by the column.
    ranked_df = df.assign(**{col: values}).sort_values(col, ascending=False).head(n)
    columns = [str(c) for c in ranked_df.columns]
    rows = [[_native(v) for v in rec] for rec in ranked_df.itertuples(index=False, name=None)]
    return AnalysisResult(
        analysis_type="top_n",
        description=f"Top {n} rows by '{col}'.",
        columns=columns,
        rows=rows,
        row_count=len(rows),
    )


# ---------------------------------------------------------------------------
# Result normalization helpers
# ---------------------------------------------------------------------------

def _series_to_result(
    analysis_type: str, series: pd.Series, key_name: str, value_name: str,
    description: str,
) -> AnalysisResult:
    """Turn a pandas Series (index -> value) into a two-column result table."""
    rows = [[_native(idx), _native(val)] for idx, val in series.items()]
    return AnalysisResult(
        analysis_type=analysis_type,
        description=description,
        columns=[key_name, value_name],
        rows=rows,
        row_count=len(rows),
    )


def _scalar_result(
    analysis_type: str, scalar: int | float, description: str
) -> AnalysisResult:
    """Wrap a single number as both a scalar and a 1x1 result table."""
    return AnalysisResult(
        analysis_type=analysis_type,
        description=description,
        columns=["result"],
        rows=[[scalar]],
        row_count=1,
        scalar=scalar,
    )


# ---------------------------------------------------------------------------
# Small guards / converters
# ---------------------------------------------------------------------------

def _require_value_column(plan: QueryPlan) -> str:
    if not plan.value_column:
        raise ExecutionError(
            f"analysis_type '{plan.analysis_type}' needs a value_column."
        )
    return plan.value_column


def _require_columns(df: pd.DataFrame, cols: list[str], where: str) -> None:
    missing = [c for c in cols if c not in df.columns]
    if missing:
        raise ExecutionError(
            f"Column(s) {missing} not found in {where}. "
            f"Available: {list(df.columns)}"
        )


def _native(value):
    """Convert a numpy/pandas scalar to a JSON-safe Python value (NaN -> None)."""
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    if hasattr(value, "item"):  # numpy scalar
        try:
            return value.item()
        except Exception:
            return value
    return value
