
from unittest.mock import AsyncMock, Mock

import boto3
from fastapi.testclient import TestClient

from main import app
from integrations import bedrock_mcp

import pytest

from integrations.tenant_security import TenantContext

client = TestClient(app)
@pytest.fixture(autouse=True)
def configure_test_tenant(monkeypatch):
    """Configure a fictional hotel for each test."""
    monkeypatch.setenv(
        "HOTEL_TENANT_ID",
        "hotel_tokyo",
    )

def test_mcp_endpoint_disabled(monkeypatch):
    monkeypatch.delenv("ENABLE_MCP_TOOLS", raising=False)

    response = client.post(
        "/ask/tools",
        json={"question": "Are deluxe rooms available?"},
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "MCP tool mode is disabled."


def test_mcp_endpoint_returns_synthetic_data(monkeypatch):
    monkeypatch.setenv("ENABLE_MCP_TOOLS", "true")

    fake_bedrock_client = Mock()

    # Prevent any real AWS client from being created.
    mock_create_client = Mock(return_value=fake_bedrock_client)
    monkeypatch.setattr(boto3, "client", mock_create_client)

    fake_answer = {
        "answer": "There are 3 deluxe rooms available.",
        "tool_used": "check_room_availability",
        "tool_data": {
            "found": True,
            "room_type": "deluxe",
            "available_rooms": 3,
            "price_jpy": 18000,
            "currency": "JPY",
            "data_type": "synthetic",
        },
    }

    # Replace the real Bedrock/MCP workflow.
    mock_answer = AsyncMock(return_value=fake_answer)
    monkeypatch.setattr(
        bedrock_mcp,
        "answer_with_tools",
        mock_answer,
    )

    response = client.post(
        "/ask/tools",
        json={
            "question": "How many deluxe rooms are available?"
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["tool_used"] == "check_room_availability"
    assert data["tool_data"]["available_rooms"] == 3
    assert data["tool_data"]["price_jpy"] == 18000
    assert data["demo_data"] is True
    assert "fictional" in data["disclaimer"].lower()

    mock_answer.assert_awaited_once_with(
        "How many deluxe rooms are available?",
        fake_bedrock_client,
        tenant_context=TenantContext("hotel_tokyo"),
    )
    mock_create_client.assert_called_once()


def test_mcp_endpoint_rejects_invalid_questions(monkeypatch):
    monkeypatch.setenv("ENABLE_MCP_TOOLS", "true")

    invalid_questions = [
        "",
        "   ",
        "A" * 501,
    ]

    for question in invalid_questions:
        response = client.post(
            "/ask/tools",
            json={"question": question},
        )

        assert response.status_code == 422

def test_mcp_endpoint_handles_service_failure(monkeypatch):
    monkeypatch.setenv("ENABLE_MCP_TOOLS", "true")

    fake_bedrock_client = Mock()

    monkeypatch.setattr(
        boto3,
        "client",
        Mock(return_value=fake_bedrock_client),
    )

    mock_answer = AsyncMock(
        side_effect=RuntimeError("Simulated internal service error")
    )

    monkeypatch.setattr(
        bedrock_mcp,
        "answer_with_tools",
        mock_answer,
    )

    response = client.post(
        "/ask/tools",
        json={"question": "Are deluxe rooms available?"},
    )

    assert response.status_code == 502
    assert response.json() == {
        "detail": "AI tool service is temporarily unavailable."
    }

    assert "Simulated internal service error" not in response.text


def test_mcp_endpoint_handles_client_creation_failure(monkeypatch):
    monkeypatch.setenv("ENABLE_MCP_TOOLS", "true")

    monkeypatch.setattr(
        boto3,
        "client",
        Mock(side_effect=RuntimeError("AWS client creation failed")),
    )

    response = client.post(
        "/ask/tools",
        json={"question": "Are deluxe rooms available?"},
    )

    assert response.status_code == 502
    assert response.json()["detail"] == (
        "AI tool service is temporarily unavailable."
    )

    assert "AWS client creation failed" not in response.text


@pytest.mark.parametrize(
    "tenant_id",
    [None, "unknown_hotel"],
)
def test_mcp_rejects_invalid_tenant_configuration(
    monkeypatch,
    tenant_id,
):
    monkeypatch.setenv("ENABLE_MCP_TOOLS", "true")

    if tenant_id is None:
        monkeypatch.delenv(
            "HOTEL_TENANT_ID",
            raising=False,
        )
    else:
        monkeypatch.setenv(
            "HOTEL_TENANT_ID",
            tenant_id,
        )

    # Confirm invalid configuration is rejected
    # before the application contacts AWS.
    mock_create_client = Mock()

    monkeypatch.setattr(
        boto3,
        "client",
        mock_create_client,
    )

    response = client.post(
        "/ask/tools",
        json={
            "question": "Are deluxe rooms available?",
        },
    )

    assert response.status_code == 503

    assert response.json() == {
        "detail": "Hotel tenant is not configured.",
    }

    mock_create_client.assert_not_called()


def test_guest_cannot_override_tenant(monkeypatch):
    monkeypatch.setenv("ENABLE_MCP_TOOLS", "true")
    monkeypatch.setenv("HOTEL_TENANT_ID", "hotel_tokyo")

    mock_create_client = Mock()
    monkeypatch.setattr(
        boto3,
        "client",
        mock_create_client,
    )

    response = client.post(
        "/ask/tools",
        json={
            "question": "How many deluxe rooms are available?",
            "tenant_id": "hotel_osaka",
        },
    )

    assert response.status_code == 422
    mock_create_client.assert_not_called()
