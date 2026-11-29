
from pathlib import Path

from mcp.server import MCPServer


mcp = MCPServer(name="Hotel AI Tools")

KNOWLEDGE_DIR = Path(__file__).resolve().parents[1] / "knowledge"

ALLOWED_DOCUMENTS = {
    "checkin": "checkin.md",
    "parking": "parking.md",
    "dining": "dining.md",
}


@mcp.tool()
def get_hotel_info(topic: str) -> dict:
    """Read fictional hotel information by topic.

    Available topics: checkin, parking, dining.
    This tool is read-only.
    """
    filename = ALLOWED_DOCUMENTS.get(topic.lower().strip())

    if filename is None:
        return {
            "found": False,
            "message": "Unknown topic. Choose checkin, parking, or dining.",
        }

    content = (KNOWLEDGE_DIR / filename).read_text(
        encoding="utf-8"
    )

    return {
        "found": True,
        "topic": topic.lower().strip(),
        "source": filename,
        "content": content,
    }


# Fictional room availability for MCP testing.
ROOM_AVAILABILITY = {
    "standard": {
        "available_rooms": 5,
        "price_jpy": 12000,
    },
    "deluxe": {
        "available_rooms": 3,
        "price_jpy": 18000,
    },
    "suite": {
        "available_rooms": 1,
        "price_jpy": 30000,
    },
}


@mcp.tool()
def check_room_availability(room_type: str) -> dict:
    """Check fictional room availability by room type.

    Available room types: standard, deluxe, suite.
    This tool does not create or modify reservations.
    """
    normalized_type = room_type.lower().strip()
    room = ROOM_AVAILABILITY.get(normalized_type)

    if room is None:
        return {
            "found": False,
            "message": "Unknown room type. Choose standard, deluxe, or suite.",
        }

    return {
        "found": True,
        "room_type": normalized_type,
        "available_rooms": room["available_rooms"],
        "price_jpy": room["price_jpy"],
        "currency": "JPY",
        "data_type": "synthetic",
    }


if __name__ == "__main__":
    import asyncio

    asyncio.run(mcp.run_stdio_async())
