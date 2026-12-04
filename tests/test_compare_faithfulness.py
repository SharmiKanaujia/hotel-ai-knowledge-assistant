
import sys

from evaluations.compare_faithfulness import (
    calculate_metrics,
    main,
)


def test_all_predictions_correct():
    predictions = [
        (True, True),
        (False, False),
    ]

    metrics = calculate_metrics(predictions)

    assert metrics["correct"] == 2
    assert metrics["total"] == 2
    assert metrics["false_positives"] == 0
    assert metrics["false_negatives"] == 0


def test_unsupported_answer_accepted():
    predictions = [(False, True)]

    metrics = calculate_metrics(predictions)

    assert metrics["correct"] == 0
    assert metrics["false_positives"] == 1
    assert metrics["false_negatives"] == 0


def test_faithful_answer_rejected():
    predictions = [(True, False)]

    metrics = calculate_metrics(predictions)

    assert metrics["correct"] == 0
    assert metrics["false_positives"] == 0
    assert metrics["false_negatives"] == 1


def test_offline_comparison(monkeypatch, capsys):
    monkeypatch.setattr(
        sys,
        "argv",
        ["compare_faithfulness"],
    )

    main()

    output = capsys.readouterr().out

    assert "Correct: 12/16" in output
    assert "Accuracy: 75.0%" in output
    assert "Unsupported answers accepted: 1" in output
    assert "Faithful answers rejected: 3" in output
    assert "Bedrock judge skipped" in output
