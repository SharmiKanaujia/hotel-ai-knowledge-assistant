import asyncio
from unittest.mock import Mock

from integrations.bedrock_mcp import answer_with_tools
from integrations.bedrock_mcp import clean_model_answer
from integrations.tenant_security import TenantContext

def test_clean_model_answer():
    raw = (
        "<thinking>Internal model-generated text.</thinking>\n"
        "There are 3 deluxe rooms available."
    )

    result = clean_model_answer(raw)

    assert result == "There are 3 deluxe rooms available."
    assert "<thinking>" not in result

def test_bedrock_mcp_room_availability():
    # Simulate Bedrock requesting our MCP tool.
    first_response = {
        "stopReason": "tool_use",
        "output": {
            "message": {
                "role": "assistant",
                "content": [{
                    "toolUse": {
                        "toolUseId": "test-tool-001",
                        "name": "check_room_availability",
                        "input": {"room_type": "deluxe"},
                    }
                }],
            }
        },
    }

    # Simulate Bedrock's final answer after receiving tool data.
    second_response = {
        "stopReason": "end_turn",
        "output": {
            "message": {
                "role": "assistant",
                "content": [{
                    "text": "There are 3 deluxe rooms available."
                }],
            }
        },
    }

    bedrock = Mock()
    bedrock.converse.side_effect = [
        first_response,
        second_response,
    ]

    result = asyncio.run(
        answer_with_tools(
            "How many deluxe rooms are available?",
            bedrock,
        )
    )

    assert result["tool_used"] == "check_room_availability"
    assert result["tool_data"]["room_type"] == "deluxe"
    assert result["tool_data"]["available_rooms"] == 3
    assert result["tool_data"]["data_type"] == "synthetic"
    assert result["answer"] == "There are 3 deluxe rooms available."

    # Bedrock should be called twice:
    # first for tool selection, then for the final answer.
    assert bedrock.converse.call_count == 2

    # Verify that the actual MCP result was sent back to Bedrock.
    second_call = bedrock.converse.call_args_list[1]
    messages = second_call.kwargs["messages"]

    tool_result = messages[-1]["content"][0]["toolResult"]

    assert tool_result["toolUseId"] == "test-tool-001"
    assert tool_result["content"][0]["json"]["available_rooms"] == 3

import pytest

def test_bedrock_rejects_unauthorized_tool():
    fake_response = {
        "stopReason": "tool_use",
        "output": {
            "message": {
                "role": "assistant",
                "content": [{
                    "toolUse": {
                        "toolUseId": "test-tool-002",
                        "name": "delete_reservation",
                        "input": {"booking_id": "123"},
                    }
                }],
            }
        },
    }

    bedrock = Mock()
    bedrock.converse.return_value = fake_response

    with pytest.raises(ValueError, match="Tool not permitted"):
        asyncio.run(
            answer_with_tools(
                "Delete reservation 123",
                bedrock,
            )
        )

    assert bedrock.converse.call_count == 1


def test_bedrock_rejects_invalid_room_type():
    fake_response = {
        "stopReason": "tool_use",
        "output": {
            "message": {
                "role": "assistant",
                "content": [{
                    "toolUse": {
                        "toolUseId": "test-tool-003",
                        "name": "check_room_availability",
                        "input": {"room_type": "../../secrets"},
                    }
                }],
            }
        },
    }

    bedrock = Mock()
    bedrock.converse.return_value = fake_response

    with pytest.raises(ValueError, match="Invalid tool arguments"):
        asyncio.run(
            answer_with_tools(
                "Check room availability",
                bedrock,
            )
        )

    assert bedrock.converse.call_count == 1


def test_bedrock_answers_without_tool():
    fake_response = {
        "stopReason": "end_turn",
        "output": {
            "message": {
                "role": "assistant",
                "content": [{
                    "text": "Hello! How can I help you?"
                }],
            }
        },
    }

    bedrock = Mock()
    bedrock.converse.return_value = fake_response

    result = asyncio.run(
        answer_with_tools("Hello!", bedrock)
    )

    assert result["answer"] == "Hello! How can I help you?"
    assert result["tool_used"] is None

    # No second Bedrock call should be necessary.
    assert bedrock.converse.call_count == 1


def test_bedrock_removes_thinking_from_tool_answer():
    first_response = {
        "stopReason": "tool_use",
        "output": {
            "message": {
                "role": "assistant",
                "content": [{
                    "toolUse": {
                        "toolUseId": "test-tool-cleanup",
                        "name": "check_room_availability",
                        "input": {"room_type": "deluxe"},
                    }
                }],
            }
        },
    }

    second_response = {
        "stopReason": "end_turn",
        "output": {
            "message": {
                "role": "assistant",
                "content": [{
                    "text": (
                        "<thinking>Using the room tool.</thinking>\n"
                        "There are 3 deluxe rooms available."
                    )
                }],
            }
        },
    }

    bedrock = Mock()
    bedrock.converse.side_effect = [
        first_response,
        second_response,
    ]

    result = asyncio.run(
        answer_with_tools(
            "How many deluxe rooms are available?",
            bedrock,
        )
    )

    assert result["answer"] == "There are 3 deluxe rooms available."
    assert "<thinking>" not in result["answer"]
    assert result["tool_used"] == "check_room_availability"
    assert bedrock.converse.call_count == 2



def test_bedrock_rejects_extra_tool_arguments():
    fake_response = {
        "stopReason": "tool_use",
        "output": {
            "message": {
                "role": "assistant",
                "content": [{
                    "toolUse": {
                        "toolUseId": "test-extra-args",
                        "name": "check_room_availability",
                        "input": {
                            "room_type": "deluxe",
                            "admin_override": True,
                        },
                    }
                }],
            }
        },
    }

    bedrock = Mock()
    bedrock.converse.return_value = fake_response

    with pytest.raises(
        ValueError,
        match="Invalid tool arguments",
    ):
        asyncio.run(
            answer_with_tools(
                "Check deluxe room availability",
                bedrock,
            )
        )

    assert bedrock.converse.call_count == 1


import pytest


@pytest.mark.parametrize(
    "tenant_id, expected_rooms, expected_price",
    [
        ("hotel_tokyo", 3, 18000),
        ("hotel_osaka", 8, 22000),
    ],
)
def test_bedrock_uses_correct_tenant_inventory(
    tenant_id,
    expected_rooms,
    expected_price,
):
    first_response = {
        "stopReason": "tool_use",
        "output": {
            "message": {
                "role": "assistant",
                "content": [{
                    "toolUse": {
                        "toolUseId": "tenant-test-001",
                        "name": "check_room_availability",
                        "input": {"room_type": "deluxe"},
                    }
                }],
            }
        },
    }

    second_response = {
        "stopReason": "end_turn",
        "output": {
            "message": {
                "role": "assistant",
                "content": [{
                    "text": "Room availability retrieved."
                }],
            }
        },
    }

    bedrock = Mock()
    bedrock.converse.side_effect = [
        first_response,
        second_response,
    ]

    result = asyncio.run(
        answer_with_tools(
            "How many deluxe rooms are available?",
            bedrock,
            tenant_context=TenantContext(tenant_id),
        )
    )

    assert result["tool_used"] == "check_room_availability"
    assert result["tool_data"]["tenant_id"] == tenant_id
    assert result["tool_data"]["available_rooms"] == expected_rooms
    assert result["tool_data"]["price_jpy"] == expected_price

    # Verify the tenant-specific data was sent to Bedrock.
    second_call = bedrock.converse.call_args_list[1]
    messages = second_call.kwargs["messages"]
    tool_result = messages[-1]["content"][0]["toolResult"]
    tool_data = tool_result["content"][0]["json"]

    assert tool_data["tenant_id"] == tenant_id
    assert tool_data["available_rooms"] == expected_rooms
    assert bedrock.converse.call_count == 2

