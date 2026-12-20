import pytest
from integrations.tenant_security import TenantAccessDenied
import asyncio
from unittest.mock import Mock, patch
from integrations.code_mode_benchmark import (
    evaluate_benchmark_correctness,
)
from integrations.code_mode_benchmark import (
    benchmark_workflows,
)
from integrations.tenant_security import TenantContext
from integrations.code_mode_benchmark import MeteredBedrockClient

def test_benchmark_compares_equivalent_room_requests():
    traditional_bedrock = Mock()

    traditional_bedrock.converse.return_value = {
        "stopReason": "tool_use",
        "usage": {
            "inputTokens": 120,
            "outputTokens": 25,
        },
        "output": {
            "message": {
                "role": "assistant",
                "content": [
                    {
                        "toolUse": {
                            "toolUseId": "benchmark-001",
                            "name": "check_room_availability",
                            "input": {
                                "room_type": "deluxe",
                            },
                        }
                    }
                ],
            }
        },
    }

    code_mode_bedrock = Mock()

    code_mode_bedrock.converse.return_value = {
        "stopReason": "end_turn",
        "usage": {
            "inputTokens": 90,
            "outputTokens": 35,
        },
        "output": {
            "message": {
                "role": "assistant",
                "content": [
                    {
                        "text": (
                            '{"operations":['
                            '{"action":"check_room_availability",'
                            '"room_type":"deluxe"}'
                            ']}'
                        )
                    }
                ],
            }
        },
    }

    report = asyncio.run(
        benchmark_workflows(
            question="How many deluxe rooms are available?",
            tenant_context=TenantContext("hotel_tokyo"),
            traditional_client=traditional_bedrock,
            code_mode_client=code_mode_bedrock,
            expected_data={
                "tenant_id": "hotel_tokyo",
                "room_type": "deluxe",
                "available_rooms": 3,
                "price_jpy": 18000,
                "currency": "JPY",
            },
        )
    )

    assert report["traditional_correct"] is True
    assert report["code_mode_correct"] is True

    # Both workflows must return the same room data.
    assert report["results_match"] is True

    assert report["traditional"]["room_data"]["available_rooms"] == 3
    assert report["code_mode"]["room_data"]["available_rooms"] == 3

    # Both must use the authorized Tokyo inventory.
    assert report["traditional"]["room_data"]["tenant_id"] == "hotel_tokyo"
    assert report["code_mode"]["room_data"]["tenant_id"] == "hotel_tokyo"

    # Verify recorded Bedrock usage.
    assert report["traditional"]["input_tokens"] == 120
    assert report["traditional"]["output_tokens"] == 25

    assert report["code_mode"]["input_tokens"] == 90
    assert report["code_mode"]["output_tokens"] == 35

    # Each approach uses exactly one Bedrock call.
    assert report["traditional"]["model_calls"] == 1
    assert report["code_mode"]["model_calls"] == 1

    traditional_bedrock.converse.assert_called_once()
    code_mode_bedrock.converse.assert_called_once()

    # Latency must be a measured, non-negative value.
    assert report["traditional"]["latency_ms"] >= 0
    assert report["code_mode"]["latency_ms"] >= 0


def test_benchmark_correctness_detects_matching_wrong_results():
    expected = {
        "tenant_id": "hotel_tokyo",
        "room_type": "deluxe",
        "available_rooms": 3,
        "price_jpy": 18000,
        "currency": "JPY",
    }

    wrong = {
        **expected,
        "available_rooms": 99,
    }

    evaluation = evaluate_benchmark_correctness(
        traditional_data=wrong,
        code_mode_data=wrong,
        expected_data=expected,
    )

    assert evaluation["results_match"] is True
    assert evaluation["traditional_correct"] is False
    assert evaluation["code_mode_correct"] is False


def test_benchmark_correctness_detects_one_wrong_result():
    expected = {
        "tenant_id": "hotel_tokyo",
        "room_type": "deluxe",
        "available_rooms": 3,
        "price_jpy": 18000,
        "currency": "JPY",
    }

    wrong = {
        **expected,
        "price_jpy": 99999,
    }

    evaluation = evaluate_benchmark_correctness(
        traditional_data=expected,
        code_mode_data=wrong,
        expected_data=expected,
    )

    assert evaluation["results_match"] is False
    assert evaluation["traditional_correct"] is True
    assert evaluation["code_mode_correct"] is False


def test_benchmark_rejects_unknown_tenant_before_bedrock():
    traditional_bedrock = Mock()
    code_mode_bedrock = Mock()

    with pytest.raises(TenantAccessDenied):
        asyncio.run(
            benchmark_workflows(
                question="Check deluxe availability.",
                tenant_context=TenantContext("hotel_unknown"),
                traditional_client=traditional_bedrock,
                code_mode_client=code_mode_bedrock,
                expected_data={
                    "tenant_id": "hotel_tokyo",
                    "room_type": "deluxe",
                    "available_rooms": 3,
                    "price_jpy": 18000,
                    "currency": "JPY",
                },
            )
        )

    traditional_bedrock.converse.assert_not_called()
    code_mode_bedrock.converse.assert_not_called()


def test_metered_bedrock_client_accumulates_token_usage():
    bedrock = Mock()

    bedrock.converse.side_effect = [
        {
            "usage": {
                "inputTokens": 100,
                "outputTokens": 20,
            }
        },
        {
            "usage": {
                "inputTokens": 150,
                "outputTokens": 30,
            }
        },
    ]

    metered = MeteredBedrockClient(bedrock)

    first_response = metered.converse(
        modelId="test-model",
    )

    second_response = metered.converse(
        modelId="test-model",
    )

    assert first_response["usage"]["inputTokens"] == 100
    assert second_response["usage"]["inputTokens"] == 150

    assert metered.model_calls == 2
    assert metered.input_tokens == 250
    assert metered.output_tokens == 50

    assert (
        metered.input_tokens + metered.output_tokens
    ) == 300

    assert bedrock.converse.call_count == 2


def test_metered_bedrock_client_marks_missing_usage_unknown():
    bedrock = Mock()

    bedrock.converse.side_effect = [
        {
            "usage": {
                "inputTokens": 100,
                "outputTokens": 20,
            }
        },
        {
            "output": {
                "message": {
                    "role": "assistant",
                    "content": [],
                }
            }
        },
    ]

    metered = MeteredBedrockClient(bedrock)

    metered.converse(modelId="test-model")
    metered.converse(modelId="test-model")

    assert metered.model_calls == 2

    # One response did not report usage.
    # Totals must not pretend the missing usage was zero.
    assert metered.input_tokens is None
    assert metered.output_tokens is None


def test_benchmark_supports_code_mode_first():
    execution_order = []

    async def fake_traditional(*args, **kwargs):
        execution_order.append("traditional")
        return {
            "tool_used": "check_room_availability",
            "tool_data": {
                "tenant_id": "hotel_tokyo",
                "room_type": "deluxe",
                "available_rooms": 3,
                "price_jpy": 18000,
                "currency": "JPY",
            },
        }

    async def fake_code_mode(*args, **kwargs):
        execution_order.append("code_mode")
        return {
            "results": [{
                "tenant_id": "hotel_tokyo",
                "room_type": "deluxe",
                "available_rooms": 3,
                "price_jpy": 18000,
                "currency": "JPY",
            }]
        }

    with patch(
        "integrations.code_mode_benchmark.answer_with_tools",
        side_effect=fake_traditional,
    ), patch(
        "integrations.code_mode_benchmark.run_code_mode_question",
        side_effect=fake_code_mode,
    ):
        report = asyncio.run(
            benchmark_workflows(
                question="Check deluxe availability.",
                tenant_context=TenantContext("hotel_tokyo"),
                traditional_client=Mock(),
                code_mode_client=Mock(),
                expected_data={
                    "tenant_id": "hotel_tokyo",
                    "room_type": "deluxe",
                    "available_rooms": 3,
                    "price_jpy": 18000,
                    "currency": "JPY",
                },
                execution_order="code_mode_first",
            )
        )

    assert execution_order == ["code_mode", "traditional"]
    assert report["results_match"] is True
    assert report["traditional_correct"] is True
    assert report["code_mode_correct"] is True
