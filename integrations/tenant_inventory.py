
from integrations.tenant_security import (
    TenantContext,
    authorize_tenant,
)


# Fictional demonstration data.
HOTEL_INVENTORY = {
    "hotel_tokyo": {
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
    },
    "hotel_osaka": {
        "standard": {
            "available_rooms": 10,
            "price_jpy": 14000,
        },
        "deluxe": {
            "available_rooms": 8,
            "price_jpy": 22000,
        },
        "suite": {
            "available_rooms": 2,
            "price_jpy": 35000,
        },
    },
}


def get_tenant_room_availability(
    context: TenantContext,
    requested_tenant_id: str,
    room_type: str,
) -> dict:
    """Return room data only for an authorized tenant."""

    tenant_id = authorize_tenant(
        context,
        requested_tenant_id,
    )

    if not isinstance(room_type, str):
        raise ValueError("Invalid room type.")

    normalized_type = room_type.lower().strip()

    room = HOTEL_INVENTORY[tenant_id].get(normalized_type)

    if room is None:
        return {
            "found": False,
            "message": "Unknown room type.",
        }

    return {
        "found": True,
        "tenant_id": tenant_id,
        "room_type": normalized_type,
        "available_rooms": room["available_rooms"],
        "price_jpy": room["price_jpy"],
        "currency": "JPY",
        "data_type": "synthetic",
    }
