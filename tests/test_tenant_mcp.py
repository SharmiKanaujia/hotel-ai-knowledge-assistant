
import json

import pytest
from mcp import Client

from integrations.tenant_security import (
    TenantContext,
    TenantAccessDenied,
)
from mcp_server.tenant_server import create_tenant_mcp


def extract_data(result):
    assert not result.is_error

    if result.structured_content is not None:
        return result.structured_content

    for item in result.content:
        if item.type == "text":
            return json.loads(item.text)

    raise AssertionError("No tool data returned.")


@pytest.mark.anyio
async def test_tokyo_scoped_mcp():
    server = create_tenant_mcp(
        TenantContext("hotel_tokyo")
    )

    async with Client(server) as client:
        result = await client.call_tool(
            "check_room_availability",
            {"room_type": "deluxe"},
        )

    data = extract_data(result)

    assert data["tenant_id"] == "hotel_tokyo"
    assert data["available_rooms"] == 3
    assert data["price_jpy"] == 18000


@pytest.mark.anyio
async def test_osaka_scoped_mcp():
    server = create_tenant_mcp(
        TenantContext("hotel_osaka")
    )

    async with Client(server) as client:
        result = await client.call_tool(
            "check_room_availability",
            {"room_type": "deluxe"},
        )

    data = extract_data(result)

    assert data["tenant_id"] == "hotel_osaka"
    assert data["available_rooms"] == 8
    assert data["price_jpy"] == 22000


@pytest.mark.anyio
async def test_tenant_cannot_override_hotel():
    server = create_tenant_mcp(
        TenantContext("hotel_tokyo")
    )

    async with Client(server) as client:
        result = await client.call_tool(
            "check_room_availability",
            {
                "room_type": "deluxe",
                "tenant_id": "hotel_osaka",
            },
        )

    assert result.is_error


def test_unknown_tenant_cannot_create_server():
    with pytest.raises(TenantAccessDenied):
        create_tenant_mcp(
            TenantContext("unknown_hotel")
        )


def test_missing_context_cannot_create_server():
    with pytest.raises(ValueError):
        create_tenant_mcp(None)
