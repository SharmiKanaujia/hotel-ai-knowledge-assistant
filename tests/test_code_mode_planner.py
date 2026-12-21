import pytest
from pydantic import ValidationError
from unittest.mock import Mock

from integrations.code_mode_planner import generate_code_mode_plan


def test_bedrock_generates_valid_code_mode_plan():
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

    plan = generate_code_mode_plan(
        "Compare deluxe and suite availability.",
        bedrock,
    )

    assert len(plan.operations) == 2
    assert plan.operations[0].room_type == "deluxe"
    assert plan.operations[1].room_type == "suite"

    bedrock.converse.assert_called_once()


@pytest.mark.parametrize(
    "model_output",
    [
        # Unauthorized operation
        '{"operations":[{"action":"delete_reservation",'
        '"room_type":"deluxe"}]}',

        # Attempt to override tenant identity
        '{"operations":[{"action":"check_room_availability",'
        '"room_type":"deluxe","tenant_id":"hotel_osaka"}]}',

        # Arbitrary Python code rather than JSON
        'import os; os.system("echo unsafe")',

        # More than three operations
        '{"operations":['
        + ",".join(
            '{"action":"check_room_availability",'
            '"room_type":"deluxe"}'
            for _ in range(4)
        )
        + "]}",
    ],
)
def test_planner_rejects_unsafe_model_output(model_output):
    bedrock = Mock()

    bedrock.converse.return_value = {
        "stopReason": "end_turn",
        "output": {
            "message": {
                "role": "assistant",
                "content": [{"text": model_output}],
            }
        },
    }

    with pytest.raises((ValidationError, ValueError)):
        generate_code_mode_plan(
            "Check room availability.",
            bedrock,
        )

    bedrock.converse.assert_called_once()


def test_planner_rejects_incomplete_response():
    bedrock = Mock()

    bedrock.converse.return_value = {
        "stopReason": "max_tokens",
        "output": {
            "message": {
                "role": "assistant",
                "content": [
                    {"text": '{"operations": ['}
                ],
            }
        },
    }

    with pytest.raises(
        ValueError,
        match="Incomplete planner response",
    ):
        generate_code_mode_plan(
            "Compare deluxe and suite availability.",
            bedrock,
        )

    bedrock.converse.assert_called_once()


def test_planner_accepts_fenced_json():
    bedrock = Mock()

    bedrock.converse.return_value = {
        "stopReason": "end_turn",
        "output": {
            "message": {
                "role": "assistant",
                "content": [{
                    "text": (
                        "```json\n"
                        '{"operations":['
                        '{"action":"check_room_availability",'
                        '"room_type":"deluxe"}'
                        "]}\n"
                        "```"
                    )
                }],
            }
        },
    }

    plan = generate_code_mode_plan(
        "How many deluxe rooms are available?",
        bedrock,
    )

    assert len(plan.operations) == 1
    assert plan.operations[0].room_type == "deluxe"
    bedrock.converse.assert_called_once()
