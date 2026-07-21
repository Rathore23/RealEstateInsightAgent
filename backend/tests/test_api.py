from fastapi.testclient import TestClient

import main as main_module
from config import API_KEY
from main import app


def test_health_endpoint():
    with TestClient(app) as client:
        response = client.get("/health")
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "ok"
        assert "db_connected" in body
        assert "model" in body


def test_query_missing_api_key_rejected():
    with TestClient(app) as client:
        response = client.post("/api/query", json={"question": "test"})
        assert response.status_code == 401


def test_query_wrong_api_key_rejected():
    with TestClient(app) as client:
        response = client.post(
            "/api/query",
            json={"question": "test"},
            headers={"X-API-Key": "wrong-key"},
        )
        assert response.status_code == 401


def test_query_empty_question_rejected():
    with TestClient(app) as client:
        response = client.post(
            "/api/query",
            json={"question": "   "},
            headers={"X-API-Key": API_KEY},
        )
        assert response.status_code == 400


def test_query_off_topic_returns_unrelated_response():
    # Uses the real, unpatched answer_question — the guardrail lives inside it,
    # not in the route, so this exercises the actual end-to-end short-circuit
    # (see test_guardrail.py for direct verification that the agent is never invoked).
    with TestClient(app) as client:
        response = client.post(
            "/api/query",
            json={"question": "What is the weather today?"},
            headers={"X-API-Key": API_KEY},
        )
        assert response.status_code == 200
        assert "commercial property dataset" in response.json()["answer"]


def test_query_on_topic_wires_through_to_answer_question(monkeypatch):
    captured = {}

    def fake_answer_question(question: str) -> str:
        captured["question"] = question
        return "There are 25 properties."

    monkeypatch.setattr(main_module, "answer_question", fake_answer_question)

    with TestClient(app) as client:
        response = client.post(
            "/api/query",
            json={"question": "How many properties are there?"},
            headers={"X-API-Key": API_KEY},
        )
        assert response.status_code == 200
        body = response.json()
        assert body["answer"] == "There are 25 properties."
        assert "query_time_ms" in body
        assert captured["question"] == "How many properties are there?"
