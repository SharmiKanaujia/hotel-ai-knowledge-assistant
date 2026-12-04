
import json
from unittest.mock import Mock

import pytest

from evaluations.faithfulness_judge import (
    DEFAULT_MODEL_ID,
    judge_faithfulness,
)


def make_client(verdict):
    """Create a fake Bedrock client."""
    client = Mock()

    client.converse.return_value = {
        "output": {
            "message": {
                "content": [
                    {"text": json.dumps(verdict)}
                ]
            }
        }
    }

    return client


def test_supported_answer():
    client = make_client({
        "faithful": True,
        "reason": "The check-in time matches the evidence.",
    })

    result = judge_faithfulness(
        "Check-in begins at 3:00 PM.",
        "Check-in begins at 3:00 PM.",
        client,
    )

    assert result["faithful"] is True
    assert "check-in" in result["reason"].lower()
    client.converse.assert_called_once()


def test_unsupported_answer():
    client = make_client({
        "faithful": False,
        "reason": "The evidence does not mention a fee.",
    })

    result = judge_faithfulness(
        "Parking is available.",
        "Parking costs 2,000 JPY.",
        client,
    )

    assert result["faithful"] is False


def test_correct_model_and_inference_settings():
    client = make_client({
        "faithful": True,
        "reason": "Supported by the evidence.",
    })

    judge_faithfulness(
        "Parking is available.",
        "Parking is available.",
        client,
    )

    kwargs = client.converse.call_args.kwargs

    assert kwargs["modelId"] == DEFAULT_MODEL_ID
    assert kwargs["inferenceConfig"]["temperature"] == 0
    assert kwargs["inferenceConfig"]["maxTokens"] == 300

    user_message = kwargs["messages"][0]["content"][0]["text"]

    assert "<evidence>" in user_message
    assert "<answer>" in user_message


def test_invalid_json():
    client = Mock()

    client.converse.return_value = {
        "output": {
            "message": {
                "content": [
                    {"text": "This is not JSON"}
                ]
            }
        }
    }

    with pytest.raises(ValueError, match="invalid JSON"):
        judge_faithfulness(
            "Parking is available.",
            "Parking is free.",
            client,
        )


def test_missing_faithful_field():
    client = make_client({
        "reason": "Missing verdict.",
    })

    with pytest.raises(ValueError, match="boolean faithful"):
        judge_faithfulness(
            "Parking is available.",
            "Parking is available.",
            client,
        )


def test_rejects_string_boolean():
    client = make_client({
        "faithful": "true",
        "reason": "Incorrect data type.",
    })

    with pytest.raises(ValueError, match="boolean faithful"):
        judge_faithfulness(
            "Parking is available.",
            "Parking is available.",
            client,
        )


def test_missing_reason():
    client = make_client({
        "faithful": True,
    })

    with pytest.raises(ValueError, match="provide a reason"):
        judge_faithfulness(
            "Parking is available.",
            "Parking is available.",
            client,
        )


def test_missing_response_text():
    client = Mock()

    client.converse.return_value = {
        "output": {
            "message": {
                "content": []
            }
        }
    }

    with pytest.raises(ValueError, match="no text"):
        judge_faithfulness(
            "Parking is available.",
            "Parking is available.",
            client,
        )


def test_accepts_json_markdown_code_fence():
    client = Mock()

    client.converse.return_value = {
        "output": {
            "message": {
                "content": [
                    {
                        "text": (
                            "```json\n"
                            '{\n'
                            '  "faithful": false,\n'
                            '  "reason": "The check-in time contradicts the evidence."\n'
                            '}\n'
                            "```"
                        )
                    }
                ]
            }
        }
    }

    result = judge_faithfulness(
        "Check-in begins at 3:00 PM. Check-out is at 11:00 AM.",
        "Check-in begins at 11:00 AM.",
        client,
    )

    assert result["faithful"] is False
    assert "contradicts" in result["reason"]
