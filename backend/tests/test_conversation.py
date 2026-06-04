"""
Tests for multi-turn conversation support.

Covers the conversation store, that history reaches the planner, and that
/chat records turns across requests.
"""

import io
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.models.plan import QueryPlan
from app.store.conversation_store import ConversationStore

client = TestClient(app)


# --- the store itself --------------------------------------------------------

def test_history_append_and_get():
    store = ConversationStore()
    store.append("s1", "user", "revenue by region")
    store.append("s1", "assistant", "North: 150, South: 200")
    history = store.get("s1")
    assert [m["role"] for m in history] == ["user", "assistant"]
    assert history[0]["content"] == "revenue by region"


def test_history_is_capped():
    store = ConversationStore(max_turns=1)  # keep at most 2 messages
    for i in range(6):
        store.append("s1", "user", f"q{i}")
    assert len(store.get("s1")) <= 2


def test_sessions_are_isolated():
    store = ConversationStore()
    store.append("a", "user", "hi")
    assert store.get("b") == []


# --- end-to-end: /chat records and reuses history ----------------------------

SALES = b"region,revenue\nNorth,100\nSouth,200\nNorth,50\n"


def _upload() -> str:
    r = client.post("/upload", files=[("files", ("sales.csv", io.BytesIO(SALES), "text/csv"))])
    return r.json()["session_id"]


def _plan(**kw) -> QueryPlan:
    base = dict(
        tables=["sales"], join_key=None, analysis_type="sum",
        value_column="revenue", group_by=None, n=None,
        chart_required=False, chart_type=None,
    )
    base.update(kw)
    return QueryPlan(**base)


def test_second_question_passes_history_to_planner():
    session = _upload()
    with patch(
        "app.services.chat_service.llm_planner.plan", return_value=_plan()
    ) as mock_plan:
        client.post("/chat", json={"session_id": session, "message": "total revenue?"})
        client.post("/chat", json={"session_id": session, "message": "now by region"})

    # The FIRST call had no history; the SECOND call should receive the first turn.
    first_history = mock_plan.call_args_list[0].kwargs["history"]
    second_history = mock_plan.call_args_list[1].kwargs["history"]
    assert first_history == []
    assert any("total revenue?" in m["content"] for m in second_history)
