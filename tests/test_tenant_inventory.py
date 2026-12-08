
import pytest

from integrations.tenant_inventory import (
    get_tenant_room_availability,
)

from integrations.tenant_security import (
    TenantContext,
    TenantAccessDenied,
)


def test_tokyo_inventory():
    result = get_tenant_room_availability(
        TenantContext("hotel_tokyo"),
        "hotel_tokyo",
        "deluxe",
    )

    assert result["available_rooms"] == 3
    assert result["price_jpy"] == 18000
    assert result["tenant_id"] == "hotel_tokyo"


def test_osaka_inventory():
    result = get_tenant_room_availability(
        TenantContext("hotel_osaka"),
        "hotel_osaka",
        "deluxe",
    )

    assert result["available_rooms"] == 8
    assert result["price_jpy"] == 22000
    assert result["tenant_id"] == "hotel_osaka"


def test_tokyo_cannot_read_osaka_inventory():
    with pytest.raises(TenantAccessDenied):
        get_tenant_room_availability(
            TenantContext("hotel_tokyo"),
            "hotel_osaka",
            "deluxe",
        )


def test_osaka_cannot_read_tokyo_inventory():
    with pytest.raises(TenantAccessDenied):
        get_tenant_room_availability(
            TenantContext("hotel_osaka"),
            "hotel_tokyo",
            "deluxe",
        )


def test_invalid_room_type():
    result = get_tenant_room_availability(
        TenantContext("hotel_tokyo"),
        "hotel_tokyo",
        "penthouse",
    )

    assert result["found"] is False
