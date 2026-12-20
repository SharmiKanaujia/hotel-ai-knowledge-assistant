import pytest
from unittest.mock import Mock

import asyncio
from unittest.mock import AsyncMock, patch

from integrations.code_mode_benchmark_runner import (
    run_benchmark_trials,
    export_benchmark_report,

)
import json


def test_benchmark_runner_aggregates_trials():
    trial_results = [
        {
            "results_match": True,
            "traditional_correct": True,
            "code_mode_correct": True,
            "traditional": {
                "latency_ms": 100.0,
                "input_tokens": 120,
                "output_tokens": 20,
                "model_calls": 1,
            },
            "code_mode": {
                "latency_ms": 80.0,
                "input_tokens": 90,
                "output_tokens": 30,
                "model_calls": 1,
            },
        },
        {
            "results_match": True,
            "traditional_correct": True,
            "code_mode_correct": False,
            "traditional": {
                "latency_ms": 120.0,
                "input_tokens": 130,
                "output_tokens": 25,
                "model_calls": 1,
            },
            "code_mode": {
                "latency_ms": 100.0,
                "input_tokens": None,
                "output_tokens": None,
                "model_calls": 1,
            },
        },
    ]

    with patch(
        "integrations.code_mode_benchmark_runner.benchmark_workflows",
        new_callable=AsyncMock,
        side_effect=trial_results,
    ) as mock_benchmark:
        report = asyncio.run(
            run_benchmark_trials(
                trials=2,
                question="Check deluxe availability.",
                tenant_context="test-tenant",
                traditional_client_factory=lambda: object(),
                code_mode_client_factory=lambda: object(),
                expected_data={"room_type": "deluxe"},
            )
        )

    assert mock_benchmark.await_count == 2
    assert report["trial_count"] == 2


    # Keep individual measurements for later analysis.
    assert len(report["trials"]) == 2

    assert report["trials"][0]["trial_number"] == 1
    assert report["trials"][1]["trial_number"] == 2

    assert report["trials"][0]["traditional"]["latency_ms"] == 100.0
    assert report["trials"][1]["traditional"]["latency_ms"] == 120.0

    assert report["trials"][0]["code_mode_correct"] is True
    assert report["trials"][1]["code_mode_correct"] is False

    assert report["traditional"]["average_latency_ms"] == 110.0
    assert report["code_mode"]["average_latency_ms"] == 90.0

    assert report["traditional"]["correctness_rate"] == 1.0
    assert report["code_mode"]["correctness_rate"] == 0.5

    # Missing usage must not be treated as zero.
    assert report["code_mode"]["total_input_tokens"] is None
    assert report["code_mode"]["total_output_tokens"] is None

    assert report["traditional"]["total_input_tokens"] == 250
    assert report["traditional"]["total_output_tokens"] == 45

    assert report["traditional"]["total_model_calls"] == 2
    assert report["code_mode"]["total_model_calls"] == 2


@pytest.mark.parametrize(
    "trials",
    [0, -1, 21, 100, True, 2.5],
)
def test_benchmark_runner_rejects_invalid_trial_count(trials):
    traditional_factory = Mock()
    code_mode_factory = Mock()

    with pytest.raises(
        ValueError,
        match="trials must be an integer between 1 and 20",
    ):
        asyncio.run(
            run_benchmark_trials(
                trials=trials,
                question="Check deluxe availability.",
                tenant_context="test-tenant",
                traditional_client_factory=traditional_factory,
                code_mode_client_factory=code_mode_factory,
                expected_data={"room_type": "deluxe"},
            )
        )

    # Invalid experiments must not create Bedrock clients.
    traditional_factory.assert_not_called()
    code_mode_factory.assert_not_called()


def test_benchmark_runner_alternates_execution_order():
    orders = []

    async def fake_benchmark(**kwargs):
        orders.append(kwargs["execution_order"])

        return {
            "results_match": True,
            "traditional_correct": True,
            "code_mode_correct": True,
            "execution_order": kwargs["execution_order"],
            "traditional": {
                "latency_ms": 100.0,
                "input_tokens": 100,
                "output_tokens": 20,
                "model_calls": 1,
            },
            "code_mode": {
                "latency_ms": 90.0,
                "input_tokens": 90,
                "output_tokens": 30,
                "model_calls": 1,
            },
        }

    with patch(
        "integrations.code_mode_benchmark_runner.benchmark_workflows",
        side_effect=fake_benchmark,
    ):
        report = asyncio.run(
            run_benchmark_trials(
                trials=4,
                question="Check deluxe availability.",
                tenant_context="test-tenant",
                traditional_client_factory=lambda: object(),
                code_mode_client_factory=lambda: object(),
                expected_data={"room_type": "deluxe"},
            )
        )

    assert orders == [
        "traditional_first",
        "code_mode_first",
        "traditional_first",
        "code_mode_first",
    ]

    assert [
        trial["execution_order"]
        for trial in report["trials"]
    ] == orders


def test_export_benchmark_report_excludes_sensitive_data(tmp_path):
    report = {
        "trial_count": 1,
        "question": "Private guest question",
        "credentials": {"api_key": "secret"},
        "traditional": {
            "average_latency_ms": 100.0,
            "correctness_rate": 1.0,
            "total_input_tokens": 120,
            "total_output_tokens": 20,
            "total_model_calls": 1,
        },
        "code_mode": {
            "average_latency_ms": 90.0,
            "correctness_rate": 1.0,
            "total_input_tokens": 90,
            "total_output_tokens": 30,
            "total_model_calls": 1,
        },
        "trials": [
            {
                "trial_number": 1,
                "execution_order": "traditional_first",
                "traditional_correct": True,
                "code_mode_correct": True,
                "results_match": True,
                "traditional": {
                    "latency_ms": 100.0,
                    "input_tokens": 120,
                    "output_tokens": 20,
                    "model_calls": 1,
                    "room_data": {"guest_name": "Private Guest"},
                },
                "code_mode": {
                    "latency_ms": 90.0,
                    "input_tokens": 90,
                    "output_tokens": 30,
                    "model_calls": 1,
                },
            }
        ],
    }

    output_path = tmp_path / "benchmark.json"

    export_benchmark_report(report, output_path)

    saved = json.loads(output_path.read_text(encoding="utf-8"))

    assert saved["trial_count"] == 1
    assert saved["traditional"]["average_latency_ms"] == 100.0
    assert saved["trials"][0]["execution_order"] == "traditional_first"

    # Sensitive and unnecessary fields must not be exported.
    saved_text = output_path.read_text(encoding="utf-8")

    assert "Private guest question" not in saved_text
    assert "secret" not in saved_text
    assert "Private Guest" not in saved_text
    assert "room_data" not in saved_text
    assert "credentials" not in saved_text
