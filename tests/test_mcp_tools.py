import json
import pytest

from mcp import Client
from mcp_server.server import mcp


def get_tool_data(result):
    """Extract a dictionary from an MCP tool response."""
    assert not result.is_error

    if result.structured_content is not None:
        return result.structured_content

    for item in result.content:
        if item.type == "text":
            data = json.loads(item.text)
            if isinstance(data, dict):
                return data

    raise AssertionError("MCP tool returned no JSON object")

@pytest.mark.anyio
async def test_hotel_info():
    async with Client(mcp) as client:
        tools = await client.list_tools()
        names = {tool.name for tool in tools.tools}

        assert "get_hotel_info" in names
        assert "check_room_availability" in names

        result = await client.call_tool(
            "get_hotel_info",
            {"topic": "parking"},
        )

        assert not result.is_error
        data = get_tool_data(result)
        assert data["found"] is True
        assert data["source"] == "parking.md"


@pytest.mark.anyio
async def test_invalid_hotel_topic():
    async with Client(mcp) as client:
        result = await client.call_tool(
            "get_hotel_info",
            {"topic": "../../secrets"},
        )

        assert not result.is_error
        assert get_tool_data(result)["found"] is False


@pytest.mark.anyio
async def test_deluxe_room_availability():
    async with Client(mcp) as client:
        result = await client.call_tool(
            "check_room_availability",
            {"room_type": "deluxe"},
        )

        assert not result.is_error
        data = get_tool_data(result)
        assert data["found"] is True
        assert data["available_rooms"] == 3
        assert data["price_jpy"] == 18000
        assert data["data_type"] == "synthetic"


@pytest.mark.anyio
async def test_invalid_room_type():
    async with Client(mcp) as client:
        result = await client.call_tool(
            "check_room_availability",
            {"room_type": "penthouse"},
        )

        assert not result.is_error
        assert get_tool_data(result)["found"] is False
