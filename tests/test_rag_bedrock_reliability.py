import json
import pytest
import pytest
from unittest.mock import Mock, patch

from botocore.exceptions import ClientError

from rag.llm import generate_answer


def test_rag_retries_transient_bedrock_failure():
    bedrock = Mock()

    throttling_error = ClientError(
        {
            "Error": {
                "Code": "ThrottlingException",
                "Message": "Request throttled",
            }
        },
        "Converse",
    )

    bedrock.converse.side_effect = [
        throttling_error,
        {
            "usage": {
                "inputTokens": 100,
                "outputTokens": 20,
                "totalTokens": 120,
            },
            "output": {
                "message": {
                    "content": [
                        {"text": "Check-in starts at 3 PM."}
                    ]
                }
            },
        },
    ]

    with (
        patch(
            "rag.llm.prepare_rag",
            return_value={
                "prompt": "Answer using hotel information.",
                "sources": ["checkin.md"],
            },
        ),
        patch(
            "evaluations.bedrock_retry.time.sleep",
        ),
    ):
        result = generate_answer(
            "When can I check in?",
            client=bedrock,
        )

    assert result["answer"] == "Check-in starts at 3 PM."
    assert result["sources"] == ["checkin.md"]
    assert bedrock.converse.call_count == 2



def test_rag_does_not_retry_access_denied():
    bedrock = Mock()

    bedrock.converse.side_effect = ClientError(
        {
            "Error": {
                "Code": "AccessDeniedException",
                "Message": "Access denied",
            }
        },
        "Converse",
    )

    with patch(
        "rag.llm.prepare_rag",
        return_value={
            "prompt": "Hotel information",
            "sources": ["hotel.md"],
        },
    ):
        with pytest.raises(ClientError) as exc:
            generate_answer(
                "What time is check-in?",
                client=bedrock,
            )

    assert (
        exc.value.response["Error"]["Code"]
        == "AccessDeniedException"
    )

    # Permanent errors must not be retried.
    assert bedrock.converse.call_count == 1


def test_rag_stops_after_three_throttling_failures():
    bedrock = Mock()

    bedrock.converse.side_effect = ClientError(
        {
            "Error": {
                "Code": "ThrottlingException",
                "Message": "Request throttled",
            }
        },
        "Converse",
    )

    with (
        patch(
            "rag.llm.prepare_rag",
            return_value={
                "prompt": "Hotel information",
                "sources": ["hotel.md"],
            },
        ),
        patch(
            "evaluations.bedrock_retry.time.sleep",
        ) as sleep_mock,
    ):
        with pytest.raises(ClientError):
            generate_answer(
                "What time is check-in?",
                client=bedrock,
            )

    assert bedrock.converse.call_count == 3

    # Exponential backoff: 1 second, then 2 seconds.
    assert [
        call.args[0]
        for call in sleep_mock.call_args_list
    ] == [1.0, 2.0]



def test_rag_uses_backup_model_after_primary_retries():
    bedrock = Mock()

    throttling_error = ClientError(
        {
            "Error": {
                "Code": "ThrottlingException",
                "Message": "Request throttled",
            }
        },
        "Converse",
    )

    def fake_converse(**kwargs):
        if kwargs["modelId"] == "amazon.nova-lite-v1:0":
            raise throttling_error

        if kwargs["modelId"] == "backup-test-model":
            return {
                "usage": {
                    "inputTokens": 100,
                    "outputTokens": 25,
                    "totalTokens": 125,
                },
                "output": {
                    "message": {
                        "content": [
                            {"text": "Check-in starts at 3 PM."}
                        ]
                    }
                },
            }

        raise AssertionError("Unexpected model")

    bedrock.converse.side_effect = fake_converse

    with (
        patch.dict(
            "os.environ",
            {
                "BEDROCK_MODEL_ID": "amazon.nova-lite-v1:0",
                "BEDROCK_FALLBACK_MODEL_ID": "backup-test-model",
            },
        ),
        patch(
            "rag.llm.prepare_rag",
            return_value={
                "prompt": "Answer using hotel information.",
                "sources": ["checkin.md"],
            },
        ),
        patch(
            "evaluations.bedrock_retry.time.sleep",
        ),
    ):
        result = generate_answer(
            "When can I check in?",
            client=bedrock,
        )

    assert result["answer"] == "Check-in starts at 3 PM."
    assert result["sources"] == ["checkin.md"]

    model_ids = [
        call.kwargs["modelId"]
        for call in bedrock.converse.call_args_list
    ]

    assert model_ids == [
        "amazon.nova-lite-v1:0",
        "amazon.nova-lite-v1:0",
        "amazon.nova-lite-v1:0",
        "backup-test-model",
    ]


def test_rag_fallback_disabled_by_default():
    bedrock = Mock()

    bedrock.converse.side_effect = ClientError(
        {
            "Error": {
                "Code": "ThrottlingException",
                "Message": "Request throttled",
            }
        },
        "Converse",
    )

    with (
        patch.dict(
            "os.environ",
            {"BEDROCK_FALLBACK_MODEL_ID": ""},
        ),
        patch(
            "rag.llm.prepare_rag",
            return_value={
                "prompt": "Hotel information",
                "sources": ["hotel.md"],
            },
        ),
        patch("evaluations.bedrock_retry.time.sleep"),
    ):
        with pytest.raises(ClientError):
            generate_answer(
                "When is check-in?",
                client=bedrock,
            )

    assert bedrock.converse.call_count == 3


def test_rag_access_denied_never_uses_fallback():
    bedrock = Mock()

    bedrock.converse.side_effect = ClientError(
        {
            "Error": {
                "Code": "AccessDeniedException",
                "Message": "Access denied",
            }
        },
        "Converse",
    )

    with (
        patch.dict(
            "os.environ",
            {"BEDROCK_FALLBACK_MODEL_ID": "backup-test-model"},
        ),
        patch(
            "rag.llm.prepare_rag",
            return_value={
                "prompt": "Hotel information",
                "sources": ["hotel.md"],
            },
        ),
    ):
        with pytest.raises(ClientError):
            generate_answer(
                "When is check-in?",
                client=bedrock,
            )

    assert bedrock.converse.call_count == 1
    assert (
        bedrock.converse.call_args.kwargs["modelId"]
        != "backup-test-model"
    )


def test_fallback_metrics_report_actual_model(capsys):
    bedrock = Mock()

    def fake_converse(**kwargs):
        if kwargs["modelId"] == "primary-test-model":
            raise ClientError(
                {
                    "Error": {
                        "Code": "ServiceUnavailableException",
                        "Message": "Temporarily unavailable",
                    }
                },
                "Converse",
            )

        assert kwargs["modelId"] == "backup-test-model"

        return {
            "usage": {
                "inputTokens": 100,
                "outputTokens": 20,
                "totalTokens": 120,
            },
            "output": {
                "message": {
                    "content": [
                        {"text": "Check-in starts at 3 PM."}
                    ]
                }
            },
        }

    bedrock.converse.side_effect = fake_converse

    with (
        patch.dict(
            "os.environ",
            {
                "BEDROCK_MODEL_ID": "primary-test-model",
                "BEDROCK_FALLBACK_MODEL_ID": "backup-test-model",
            },
        ),
        patch(
            "rag.llm.prepare_rag",
            return_value={
                "prompt": "Grounded hotel prompt",
                "sources": ["checkin.md"],
            },
        ),
        patch("evaluations.bedrock_retry.time.sleep"),
    ):
        result = generate_answer(
            "When is check-in?",
            client=bedrock,
        )

    metrics = json.loads(capsys.readouterr().out.strip())

    assert metrics["model_id"] == "backup-test-model"
    assert metrics["input_tokens"] == 100
    assert metrics["output_tokens"] == 20
    assert result["answer"] == "Check-in starts at 3 PM."
    assert bedrock.converse.call_count == 4


def test_rag_raises_when_primary_and_backup_fail():
    bedrock = Mock()

    def fake_converse(**kwargs):
        if kwargs["modelId"] == "primary-test-model":
            error_code = "ThrottlingException"
        elif kwargs["modelId"] == "backup-test-model":
            error_code = "ServiceUnavailableException"
        else:
            raise AssertionError("Unexpected model")

        raise ClientError(
            {
                "Error": {
                    "Code": error_code,
                    "Message": "Temporary failure",
                }
            },
            "Converse",
        )

    bedrock.converse.side_effect = fake_converse

    with (
        patch.dict(
            "os.environ",
            {
                "BEDROCK_MODEL_ID": "primary-test-model",
                "BEDROCK_FALLBACK_MODEL_ID": "backup-test-model",
            },
        ),
        patch(
            "rag.llm.prepare_rag",
            return_value={
                "prompt": "Grounded hotel information",
                "sources": ["hotel.md"],
            },
        ),
        patch(
            "evaluations.bedrock_retry.time.sleep"
        ),
    ):
        with pytest.raises(ClientError) as exc:
            generate_answer(
                "When is check-in?",
                client=bedrock,
            )

    assert (
        exc.value.response["Error"]["Code"]
        == "ServiceUnavailableException"
    )

    model_ids = [
        call.kwargs["modelId"]
        for call in bedrock.converse.call_args_list
    ]

    assert model_ids == [
        "primary-test-model",
        "primary-test-model",
        "primary-test-model",
        "backup-test-model",
    ]
