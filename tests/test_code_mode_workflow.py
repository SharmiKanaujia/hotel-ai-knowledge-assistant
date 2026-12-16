import pytest
from pydantic import ValidationError
from unittest.mock import patch

from integrations.tenant_security import TenantAccessDenied
import asyncio
from unittest.mock import Mock

from integrations.code_mode_workflow import (
    run_code_mode_question,
)
from integrations.tenant_security import TenantContext


def test_code_mode_workflow_executes_ai_generated_plan():
    # Simulate Bedrock generating a valid plan.
    bedrock = Mock()

    bedrock.converse.return_value = {
        "stopReason": "end_turn",
        "output": {
            "message": {
                "role": "assistant",
                "content": [
                    {
                        "text": (
                            '{"operations":['
                            '{"action":"check_room_availability",'
                            '"room_type":"deluxe"},'
                            '{"action":"check_room_availability",'
                            '"room_type":"suite"}'
                            ']}'
                        )
                    }
                ],
            }
        },
    }

    result = asyncio.run(
        run_code_mode_question(
            "Compare deluxe and suite availability.",
            bedrock,
            TenantContext("hotel_tokyo"),
        )
    )

    # Bedrock generates the plan.
    assert len(result["plan"]["operations"]) == 2

    # Authorized MCP executes the plan.
    assert len(result["results"]) == 2

    assert [
        item["room_type"]
        for item in result["results"]
    ] == ["deluxe", "suite"]

    # Both results belong to the authorized hotel.
    assert all(
        item["tenant_id"] == "hotel_tokyo"
        for item in result["results"]
    )

    # No unnecessary second Bedrock call.
    bedrock.converse.assert_called_once()


def test_workflow_rejects_missing_tenant_before_bedrock():
    bedrock = Mock()

    with pytest.raises(
        ValueError,
        match="Tenant context is required",
    ):
        asyncio.run(
            run_code_mode_question(
                "Check deluxe rooms.",
                bedrock,
                None,
            )
        )

    bedrock.converse.assert_not_called()


def test_workflow_rejects_unknown_tenant_before_bedrock():
    bedrock = Mock()

    with pytest.raises(TenantAccessDenied):
        asyncio.run(
            run_code_mode_question(
                "Check deluxe rooms.",
                bedrock,
                TenantContext("hotel_unknown"),
            )
        )

    bedrock.converse.assert_not_called()


def test_workflow_rejects_malicious_plan_before_mcp():
    bedrock = Mock()

    bedrock.converse.return_value = {
        "stopReason": "end_turn",
        "output": {
            "message": {
                "role": "assistant",
                "content": [
                    {
                        "text": (
                            '{"operations":['
                            '{"action":"delete_reservation",'
                            '"room_type":"deluxe"}'
                            ']}'
                        )
                    }
                ],
            }
        },
    }

    with patch(
        "integrations.code_mode.Client"
    ) as mock_mcp_client:
        with pytest.raises(ValidationError):
            asyncio.run(
                run_code_mode_question(
                    "Delete a reservation.",
                    bedrock,
                    TenantContext("hotel_tokyo"),
                )
            )

        mock_mcp_client.assert_not_called()
        bedrock.converse.assert_called_once()

