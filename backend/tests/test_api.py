from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from analyst.app import app


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def test_health(client: TestClient):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["provider"] == "mock"


def test_schema(client: TestClient):
    r = client.get("/schema")
    body = r.json()
    assert r.status_code == 200
    assert any(t["name"] == "orders" for t in body["tables"])


def test_questions_seeded(client: TestClient):
    r = client.get("/questions")
    assert r.status_code == 200 and len(r.json()) >= 20


def test_ask_returns_result(client: TestClient):
    r = client.post("/ask", json={"question": "How many products do we have?"})
    body = r.json()
    assert r.status_code == 200 and body["valid"]
    assert body["result"]["rows"][0][0] == 40


def test_ask_declines_out_of_scope(client: TestClient):
    r = client.post("/ask", json={"question": "forecast churn with deep learning"})
    body = r.json()
    assert r.status_code == 200 and body["valid"] is False and body["needs_review"]
