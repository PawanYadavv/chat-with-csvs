"""
End-to-end integration tests for POST /chat.

We upload real CSVs and run the REAL pipeline (registry -> executor ->
response builder). The ONLY thing we fake is the OpenAI planner call, by
patching llm_planner.plan to return a hand-written QueryPlan. This proves the
whole chain works without spending money or needing an API key.
"""

import io
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.models.plan import QueryPlan

client = TestClient(app)

SALES = b"region,revenue\nNorth,100\nSouth,200\nNorth,50\n"


def _upload() -> str:
    """Upload a sales CSV and return the new session_id."""
    response = client.post(
        "/upload",
        files=[("files", ("sales.csv", io.BytesIO(SALES), "text/csv"))],
    )
    assert response.status_code == 200
    return response.json()["session_id"]


def _plan(**kw) -> QueryPlan:
    base = dict(
        tables=["sales"], join_key=None, analysis_type="sum",
        value_column="revenue", group_by=None, n=None,
        chart_required=False, chart_type=None,
    )
    base.update(kw)
    return QueryPlan(**base)


def test_chat_text_answer_end_to_end():
    session = _upload()
    plan = _plan(analysis_type="sum", value_column="revenue")  # total revenue

    with patch("app.services.chat_service.llm_planner.plan", return_value=plan):
        response = client.post(
            "/chat",
            json={"session_id": session, "message": "What is total revenue?"},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["response_type"] == "text"
    assert "350" in body["text"]            # 100 + 200 + 50
    assert body["meta"]["analysis_type"] == "sum"


def test_chat_chart_answer_end_to_end():
    session = _upload()
    plan = _plan(
        analysis_type="sum", value_column="revenue", group_by="region",
        chart_required=True, chart_type="bar",
    )

    with patch("app.services.chat_service.llm_planner.plan", return_value=plan):
        response = client.post(
            "/chat",
            json={"session_id": session, "message": "Revenue by region as a chart"},
        )

    body = response.json()
    assert body["response_type"] == "both"
    assert body["chart"]["type"] == "bar"
    trace = body["chart"]["plotly_json"]["data"][0]
    # North: 100+50=150, South: 200
    assert dict(zip(trace["x"], trace["y"])) == {"North": 150.0, "South": 200.0}


def test_chat_without_upload_prompts_to_upload():
    response = client.post(
        "/chat",
        json={"session_id": "does-not-exist", "message": "total revenue?"},
    )
    assert response.status_code == 200
    assert "upload" in response.json()["text"].lower()


def test_chat_requires_message():
    response = client.post("/chat", json={"session_id": "abc123"})
    assert response.status_code == 422
