import json
from unittest.mock import Mock, patch

from rag.llm import generate_answer
from integrations.bedrock_observability import (
    build_bedrock_metrics,
)


def test_build_bedrock_metrics_extracts_usage():
    response = {
        "usage": {
            "inputTokens": 120,
            "outputTokens": 30,
            "totalTokens": 150,
        }
    }

    metrics = build_bedrock_metrics(
        response=response,
        model_id="amazon.nova-lite-v1:0",
        latency_ms=245.5,
    )


    assert metrics == {
        "event": "bedrock_inference",
        "model_id": "amazon.nova-lite-v1:0",
        "input_tokens": 120,
        "output_tokens": 30,
        "total_tokens": 150,
        "latency_ms": 245.5,
        "estimated_cost_usd": None,
    }



def test_rag_logs_safe_bedrock_metrics(capsys):
    bedrock = Mock()
    bedrock.converse.return_value = {
        "usage": {
            "inputTokens": 120,
            "outputTokens": 30,
            "totalTokens": 150,
        },
        "output": {
            "message": {
                "content": [
                    {"text": "Breakfast starts at 7 AM."}
                ]
            }
        },
    }

    private_question = "Private guest question 12345"

    with patch(
        "rag.llm.prepare_rag",
        return_value={
            "question": private_question,
            "context": "Breakfast starts at 7 AM.",
            "prompt": "Answer using hotel knowledge.",
            "sources": ["dining.md"],
        },
    ):
        result = generate_answer(
            private_question,
            client=bedrock,
        )

    output = capsys.readouterr().out.strip()
    metrics = json.loads(output)

    assert metrics["event"] == "bedrock_inference"
    assert metrics["input_tokens"] == 120
    assert metrics["output_tokens"] == 30
    assert metrics["total_tokens"] == 150
    assert metrics["latency_ms"] >= 0

    assert private_question not in output
    assert "Breakfast starts" not in output
    assert result["answer"] == "Breakfast starts at 7 AM."


def test_bedrock_metrics_calculates_estimated_cost():
    response = {
        "usage": {
            "inputTokens": 1000,
            "outputTokens": 500,
            "totalTokens": 1500,
        }
    }

    with patch.dict(
        "os.environ",
        {
            "BEDROCK_INPUT_USD_PER_MILLION_TOKENS": "0.10",
            "BEDROCK_OUTPUT_USD_PER_MILLION_TOKENS": "0.40",
        },
    ):
        metrics = build_bedrock_metrics(
            response=response,
            model_id="amazon.nova-lite-v1:0",
            latency_ms=200.0,
        )

    assert metrics["estimated_cost_usd"] == 0.0003


import pytest


def test_bedrock_metrics_handles_missing_usage():
    response = {}

    with patch.dict(
        "os.environ",
        {
            "BEDROCK_INPUT_USD_PER_MILLION_TOKENS": "0.10",
            "BEDROCK_OUTPUT_USD_PER_MILLION_TOKENS": "0.40",
        },
    ):
        metrics = build_bedrock_metrics(
            response=response,
            model_id="amazon.nova-lite-v1:0",
            latency_ms=100.0,
        )

    assert metrics["input_tokens"] is None
    assert metrics["output_tokens"] is None
    assert metrics["total_tokens"] is None
    assert metrics["estimated_cost_usd"] is None


@pytest.mark.parametrize(
    "invalid_rate",
    ["-0.10", "nan", "inf"],
)
def test_bedrock_metrics_rejects_invalid_pricing(
    invalid_rate,
):
    response = {
        "usage": {
            "inputTokens": 100,
            "outputTokens": 50,
            "totalTokens": 150,
        }
    }

    with patch.dict(
        "os.environ",
        {
            "BEDROCK_INPUT_USD_PER_MILLION_TOKENS": invalid_rate,
            "BEDROCK_OUTPUT_USD_PER_MILLION_TOKENS": "0.40",
        },
    ):
        with pytest.raises(
            ValueError,
            match="Invalid Bedrock token pricing",
        ):
            build_bedrock_metrics(
                response=response,
                model_id="amazon.nova-lite-v1:0",
                latency_ms=100.0,
            )


def test_rag_answer_succeeds_when_observability_fails():
    bedrock = Mock()

    bedrock.converse.return_value = {
        "usage": {
            "inputTokens": 120,
            "outputTokens": 30,
            "totalTokens": 150,
        },
        "output": {
            "message": {
                "content": [
                    {"text": "Breakfast starts at 7 AM."}
                ]
            }
        },
    }

    with (
        patch(
            "rag.llm.prepare_rag",
            return_value={
                "question": "When is breakfast?",
                "context": "Breakfast starts at 7 AM.",
                "prompt": "Answer from hotel knowledge.",
                "sources": ["dining.md"],
            },
        ),
        patch(
            "rag.llm.build_bedrock_metrics",
            side_effect=ValueError("Invalid pricing"),
        ),
    ):
        result = generate_answer(
            "When is breakfast?",
            client=bedrock,
        )

    assert result["answer"] == "Breakfast starts at 7 AM."
    assert result["sources"] == ["dining.md"]
    bedrock.converse.assert_called_once()

