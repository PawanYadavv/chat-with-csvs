"""
Unit tests for the LLM query planner.

We do NOT call OpenAI. Instead we inject a fake client that returns a canned
QueryPlan, which lets us test our own wiring: that we call parse() with the
right model + response_format, and correctly unwrap the result.
"""

from unittest.mock import MagicMock

from app.llm.prompts import build_planner_user_message
from app.models.plan import QueryPlan
from app.models.upload import ColumnSchema, TableSchema
from app.services import llm_planner


def _schemas():
    return {
        "products": TableSchema(
            table_id="products",
            columns=[
                ColumnSchema(name="product_id", dtype="int64", non_null_count=3,
                             null_count=0, sample_values=[1, 2, 3]),
                ColumnSchema(name="name", dtype="object", non_null_count=3,
                             null_count=0, sample_values=["A", "B", "C"]),
            ],
        ),
        "reviews": TableSchema(
            table_id="reviews",
            columns=[
                ColumnSchema(name="product_id", dtype="int64", non_null_count=9,
                             null_count=0, sample_values=[1, 1, 2]),
                ColumnSchema(name="rating", dtype="float64", non_null_count=9,
                             null_count=0, sample_values=[4.5, 3.0, 5.0]),
            ],
        ),
    }


def _fake_client(plan_obj: QueryPlan) -> MagicMock:
    """A MagicMock shaped like the OpenAI client, returning plan_obj."""
    client = MagicMock()
    completion = MagicMock()
    completion.choices = [MagicMock(message=MagicMock(parsed=plan_obj, refusal=None))]
    client.chat.completions.parse.return_value = completion
    return client


def test_plan_unwraps_structured_output():
    expected = QueryPlan(
        tables=["products", "reviews"],
        join_key="product_id",
        analysis_type="top_n",
        value_column="rating",
        group_by="name",
        n=5,
        chart_required=False,
        chart_type=None,
    )
    client = _fake_client(expected)

    result = llm_planner.plan(
        "Which products have highest ratings?", _schemas(), client=client
    )

    assert result.tables == ["products", "reviews"]
    assert result.join_key == "product_id"
    assert result.analysis_type == "top_n"
    assert result.value_column == "rating"
    assert result.group_by == "name"

    # We called parse() with our model as the structured-output format.
    _, kwargs = client.chat.completions.parse.call_args
    assert kwargs["response_format"] is QueryPlan


def test_history_is_included_in_messages():
    client = _fake_client(
        QueryPlan(
            tables=["reviews"], join_key=None, analysis_type="average",
            value_column="rating", group_by=None, n=None,
            chart_required=False, chart_type=None,
        )
    )
    history = [
        {"role": "user", "content": "average rating?"},
        {"role": "assistant", "content": "The average rating is 4.1."},
    ]

    llm_planner.plan(
        "now break it down by product", _schemas(), history=history, client=client
    )

    _, kwargs = client.chat.completions.parse.call_args
    messages = kwargs["messages"]
    assert messages[0]["role"] == "system"            # system first
    assert messages[-1]["role"] == "user"             # current question last
    # the earlier turn is in between
    assert any("average rating?" in m["content"] for m in messages)


def test_user_message_includes_schema_and_question():
    msg = build_planner_user_message("Top rated products?", _schemas())
    # The schema (table + column names) must be in the prompt...
    assert "products: product_id (int64), name (object)" in msg
    assert "reviews: product_id (int64), rating (float64)" in msg
    # ...alongside the question.
    assert "Top rated products?" in msg
