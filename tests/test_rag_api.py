
from unittest.mock import patch

from fastapi.testclient import TestClient
from main import app


client = TestClient(app)


def test_rag_endpoint(monkeypatch):
    def fake_generate_answer(question, tenant_id=None):
        assert tenant_id == "hotel_tokyo"
        return {
            "question": question,
            "answer": "Parking is available.",
            "sources": ["parking.md"],
        }

    monkeypatch.setattr(
        "main.generate_answer",
        fake_generate_answer,
    )

    monkeypatch.setenv("ENABLE_LIVE_RAG", "true")
    monkeypatch.setenv("HOTEL_TENANT_ID", "hotel_tokyo")

    response = client.post(
        "/ask/rag",
        json={"question": "Where can I leave my car?"},
    )

    assert response.status_code == 200
    assert response.json()["answer"] == "Parking is available."
    assert "parking.md" in response.json()["sources"]


def test_rag_rejects_empty_question():
    response = client.post(
        "/ask/rag",
        json={"question": ""},
    )

    assert response.status_code == 422


def test_rag_disabled_by_default(monkeypatch):
    monkeypatch.delenv("ENABLE_LIVE_RAG", raising=False)

    response = client.post(
        "/ask/rag",
        json={"question": "Where can I park my car?"},
    )

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "Live AI mode is disabled."
    )


def test_rag_api_rejects_missing_tenant(monkeypatch):
    monkeypatch.setenv("ENABLE_LIVE_RAG", "true")
    monkeypatch.delenv("HOTEL_TENANT_ID", raising=False)

    with patch("main.generate_answer") as generate:
        response = client.post(
            "/ask/rag",
            json={"question": "When is check-in?"},
        )

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "Hotel tenant is not configured."
    )
    generate.assert_not_called()


def test_rag_api_uses_server_tenant(monkeypatch):
    monkeypatch.setenv("ENABLE_LIVE_RAG", "true")
    monkeypatch.setenv("HOTEL_TENANT_ID", "hotel_tokyo")

    with patch(
        "main.generate_answer",
        return_value={
            "question": "When is check-in?",
            "answer": "Check-in starts at 3 PM.",
            "sources": ["checkin.md"],
        },
    ) as generate:
        response = client.post(
            "/ask/rag",
            json={"question": "When is check-in?"},
        )

    assert response.status_code == 200
    generate.assert_called_once_with(
        "When is check-in?",
        tenant_id="hotel_tokyo",
    )


def test_rag_api_rejects_guest_tenant_override(monkeypatch):
    monkeypatch.setenv("ENABLE_LIVE_RAG", "true")
    monkeypatch.setenv("HOTEL_TENANT_ID", "hotel_tokyo")

    with patch("main.generate_answer") as generate:
        response = client.post(
            "/ask/rag",
            json={
                "question": "When is check-in?",
                "tenant_id": "hotel_osaka",
            },
        )

    assert response.status_code == 422
    generate.assert_not_called()
