"""
Integration test for GET /health.

WHY THIS FILE EXISTS
--------------------
It proves the wiring (router -> service -> model) works end to end, and gives
you a template for testing future endpoints. FastAPI's TestClient runs the
app in-process — no separate server needed.

Run with:  pytest    (after: pip install pytest httpx)
"""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_ok():
    response = client.get("/health")

    assert response.status_code == 200

    body = response.json()
    assert body["status"] == "ok"
    assert "app_name" in body
    assert "environment" in body
