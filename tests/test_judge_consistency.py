
from unittest.mock import patch

import pytest

from evaluations.judge_consistency import evaluate_consistency


@patch("evaluations.judge_consistency.judge_faithfulness")
def test_unanimous_verdicts(mock_judge):
    mock_judge.return_value = {
        "faithful": True,
        "reason": "Supported by evidence.",
    }

    result = evaluate_consistency(
        "Check-in begins at 3 PM.",
        "Check-in starts at 3 PM.",
        bedrock_client=None,
        runs=5,
    )

    assert result["agreement"] == 1.0
    assert result["unanimous"] is True
    assert result["majority_verdict"] is True
    assert mock_judge.call_count == 5


@patch("evaluations.judge_consistency.judge_faithfulness")
def test_inconsistent_verdicts(mock_judge):
    mock_judge.side_effect = [
        {"faithful": True, "reason": "Supported."},
        {"faithful": True, "reason": "Supported."},
        {"faithful": False, "reason": "Unsupported."},
        {"faithful": True, "reason": "Supported."},
        {"faithful": True, "reason": "Supported."},
    ]

    result = evaluate_consistency(
        "Check-in begins at 3 PM.",
        "Check-in starts at 3 PM.",
        bedrock_client=None,
        runs=5,
    )

    assert result["agreement"] == pytest.approx(0.8)
    assert result["unanimous"] is False
    assert result["majority_verdict"] is True


def test_invalid_runs():
    with pytest.raises(ValueError, match="At least 2 integer runs"):
        evaluate_consistency(
            "Evidence",
            "Answer",
            bedrock_client=None,
            runs=1,
        )

@patch("evaluations.judge_consistency.judge_faithfulness")
def test_tied_verdicts(mock_judge):
    mock_judge.side_effect = [
        {"faithful": True, "reason": "Supported."},
        {"faithful": False, "reason": "Unsupported."},
        {"faithful": True, "reason": "Supported."},
        {"faithful": False, "reason": "Unsupported."},
    ]

    result = evaluate_consistency(
        "Evidence",
        "Answer",
        bedrock_client=None,
        runs=4,
    )

    assert result["majority_verdict"] is None
    assert result["agreement"] == 0.5
    assert result["unanimous"] is False


@patch("evaluations.judge_consistency.judge_faithfulness")
def test_partial_failure(mock_judge):
    mock_judge.side_effect = [
        {"faithful": True, "reason": "Supported."},
        {"faithful": True, "reason": "Supported."},
        TimeoutError("Bedrock request timed out"),
        {"faithful": False, "reason": "Unsupported."},
        {"faithful": True, "reason": "Supported."},
    ]

    result = evaluate_consistency(
        "Check-in begins at 3 PM.",
        "Check-in starts at 3 PM.",
        bedrock_client=None,
        runs=5,
    )

    assert result["successful_runs"] == 4
    assert result["failed_runs"] == 1
    assert result["majority_verdict"] is True
    assert result["agreement"] == pytest.approx(0.75)
    assert result["unanimous"] is False
    assert result["errors"][0]["run"] == 3
    assert result["errors"][0]["type"] == "TimeoutError"

@patch("evaluations.judge_consistency.judge_faithfulness")
def test_all_judge_calls_fail(mock_judge):
    mock_judge.side_effect = TimeoutError("Bedrock unavailable")

    result = evaluate_consistency(
        "Evidence",
        "Answer",
        bedrock_client=None,
        runs=3,
    )

    assert result["successful_runs"] == 0
    assert result["failed_runs"] == 3
    assert result["verdicts"] == []
    assert result["majority_verdict"] is None
    assert result["agreement"] is None
    assert result["unanimous"] is False
    assert len(result["errors"]) == 3
    assert mock_judge.call_count == 3
