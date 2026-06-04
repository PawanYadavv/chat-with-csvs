"""
Unit tests for the analysis executor (pure pandas, no LLM).

We register two real DataFrames in a registry, then run each operation by
handing the executor a hand-written QueryPlan.

Data:
  products: 1=Apple, 2=Banana, 3=Cherry
  reviews:  ratings -> Apple[5,4], Banana[3], Cherry[2,4,3]
"""

import pandas as pd
import pytest

from app.models.plan import QueryPlan
from app.services import analysis_executor
from app.store.schema_registry import SchemaRegistry


def _registry():
    reg = SchemaRegistry()
    session = reg.new_session()
    reg.register(session, "products.csv", pd.DataFrame({
        "product_id": [1, 2, 3],
        "name": ["Apple", "Banana", "Cherry"],
    }))
    reg.register(session, "reviews.csv", pd.DataFrame({
        "product_id": [1, 1, 2, 3, 3, 3],
        "rating": [5.0, 4.0, 3.0, 2.0, 4.0, 3.0],
    }))
    return reg, session


def _plan(**kw):
    base = dict(
        tables=["reviews"], join_key=None, analysis_type="count",
        value_column=None, group_by=None, n=None, chart_required=False,
        chart_type=None,
    )
    base.update(kw)
    return QueryPlan(**base)


def test_count_total_rows():
    reg, session = _registry()
    result = analysis_executor.run(_plan(analysis_type="count"), session, reg)
    assert result.scalar == 6
    assert result.row_count == 1


def test_sum_total():
    reg, session = _registry()
    result = analysis_executor.run(
        _plan(analysis_type="sum", value_column="rating"), session, reg
    )
    assert result.scalar == 21.0  # 5+4+3+2+4+3


def test_average_grouped_by_name_requires_join():
    reg, session = _registry()
    plan = _plan(
        tables=["reviews", "products"], join_key="product_id",
        analysis_type="average", value_column="rating", group_by="name",
    )
    result = analysis_executor.run(plan, session, reg)

    # rows come back as [name, mean_rating]
    as_dict = {name: val for name, val in result.rows}
    assert as_dict["Apple"] == 4.5    # (5+4)/2
    assert as_dict["Banana"] == 3.0
    assert as_dict["Cherry"] == 3.0   # (2+4+3)/3


def test_top_n_products_by_average_rating():
    reg, session = _registry()
    plan = _plan(
        tables=["reviews", "products"], join_key="product_id",
        analysis_type="top_n", value_column="rating", group_by="name", n=1,
    )
    result = analysis_executor.run(plan, session, reg)

    # highest average rating is Apple at 4.5
    assert result.rows[0] == ["Apple", 4.5]
    assert result.row_count == 1


def test_missing_value_column_raises():
    reg, session = _registry()
    with pytest.raises(analysis_executor.ExecutionError):
        analysis_executor.run(_plan(analysis_type="sum", value_column=None), session, reg)
