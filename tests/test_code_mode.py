import asyncio

from integrations.code_mode import execute_code_mode_plan
from integrations.tenant_security import (
    TenantContext,
    TenantAccessDenied,
)
import pytest
from pydantic import ValidationError

from integrations.code_mode import validate_code_mode_plan

from unittest.mock import patch
from mcp import Client

def test_accepts_valid_code_mode_plan():
    plan = validate_code_mode_plan({
        "operations": [
            {
                "action": "check_room_availability",
                "room_type": "deluxe",
            },
            {
                "action": "check_room_availability",
                "room_type": "suite",
            },
        ]
    })

    assert len(plan.operations) == 2
    assert plan.operations[0].room_type == "deluxe"
    assert plan.operations[1].room_type == "suite"


@pytest.mark.parametrize(
    "invalid_plan",
    [
        # Unsupported action
        {
            "operations": [
                {
                    "action": "delete_reservation",
                    "room_type": "deluxe",
                }
            ]
        },

        # Invalid room type
        {
            "operations": [
                {
                    "action": "check_room_availability",
                    "room_type": "../../secrets",
                }
            ]
        },

        # Attempt to override tenant identity
        {
            "operations": [
                {
                    "action": "check_room_availability",
                    "room_type": "deluxe",
                    "tenant_id": "hotel_osaka",
                }
            ]
        },

        # Empty execution plan
        {"operations": []},

        # Too many operations
        {
            "operations": [
                {
                    "action": "check_room_availability",
                    "room_type": "deluxe",
                }
            ] * 4
        },

        # Unexpected top-level field
        {
            "operations": [
                {
                    "action": "check_room_availability",
                    "room_type": "deluxe",
                }
            ],
            "admin_override": True,
        },

        # Incorrect operations data type
        {"operations": "check_room_availability"},
    ],
)
def test_rejects_invalid_code_mode_plan(invalid_plan):
    with pytest.raises(ValidationError):
        validate_code_mode_plan(invalid_plan)


@pytest.mark.parametrize(
    "tenant_id, expected_rooms, expected_price",
    [
        ("hotel_tokyo", 3, 18000),
        ("hotel_osaka", 8, 22000),
    ],
)
def test_code_mode_uses_correct_tenant(
    tenant_id,
    expected_rooms,
    expected_price,
):
    plan = {
        "operations": [
            {
                "action": "check_room_availability",
                "room_type": "deluxe",
            }
        ]
    }

    results = asyncio.run(
        execute_code_mode_plan(
            plan,
            TenantContext(tenant_id),
        )
    )

    assert len(results) == 1
    assert results[0]["tenant_id"] == tenant_id
    assert results[0]["available_rooms"] == expected_rooms
    assert results[0]["price_jpy"] == expected_price


def test_code_mode_executes_multiple_operations():
    plan = {
        "operations": [
            {
                "action": "check_room_availability",
                "room_type": "deluxe",
            },
            {
                "action": "check_room_availability",
                "room_type": "suite",
            },
        ]
    }

    results = asyncio.run(
        execute_code_mode_plan(
            plan,
            TenantContext("hotel_tokyo"),
        )
    )

    assert len(results) == 2
    assert [item["room_type"] for item in results] == [
        "deluxe",
        "suite",
    ]
    assert all(
        item["tenant_id"] == "hotel_tokyo"
        for item in results
    )


def test_code_mode_rejects_missing_tenant():
    plan = {
        "operations": [
            {
                "action": "check_room_availability",
                "room_type": "deluxe",
            }
        ]
    }

    with pytest.raises(
        ValueError,
        match="Tenant context is required",
    ):
        asyncio.run(
            execute_code_mode_plan(plan, None)
        )


def test_code_mode_rejects_unknown_tenant():
    plan = {
        "operations": [
            {
                "action": "check_room_availability",
                "room_type": "deluxe",
            }
        ]
    }

    with pytest.raises(TenantAccessDenied):
        asyncio.run(
            execute_code_mode_plan(
                plan,
                TenantContext("hotel_unknown"),
            )
        )


def test_code_mode_rejects_tenant_override():
    plan = {
        "operations": [
            {
                "action": "check_room_availability",
                "room_type": "deluxe",
                "tenant_id": "hotel_osaka",
            }
        ]
    }

    with pytest.raises(ValidationError):
        asyncio.run(
            execute_code_mode_plan(
                plan,
                TenantContext("hotel_tokyo"),
            )
        )



def test_invalid_plan_executes_zero_tools():
    plan = {
        "operations": [
            {
                "action": "check_room_availability",
                "room_type": "deluxe",
            },
            {
                "action": "delete_reservation",
                "room_type": "suite",
            },
        ]
    }

    with patch(
        "integrations.code_mode.Client"
    ) as mock_client:
        with pytest.raises(ValidationError):
            asyncio.run(
                execute_code_mode_plan(
                    plan,
                    TenantContext("hotel_tokyo"),
                )
            )

        # Validation must fail before creating an MCP client.
        mock_client.assert_not_called()


def test_code_mode_rejects_malformed_mcp_inventory():
    plan = {
        "operations": [
            {
                "action": "check_room_availability",
                "room_type": "deluxe",
            }
        ]
    }

    malformed_data = {
        "tenant_id": "hotel_tokyo",
        "found": True,
        "room_type": "deluxe",
        "available_rooms": -50,
        "price_jpy": 18000,
        "currency": "JPY",
    }

    with patch(
        "integrations.code_mode.extract_tool_data",
        return_value=malformed_data,
    ):
        with pytest.raises(
            ValueError,
            match="Invalid verified room data",
        ):
            asyncio.run(
                execute_code_mode_plan(
                    plan,
                    TenantContext("hotel_tokyo"),
                )
            )

