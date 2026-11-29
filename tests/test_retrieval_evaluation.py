
import pytest

from evaluations.evaluate import (
    load_dataset,
    evaluate_sources,
)
from rag.pipeline import prepare_rag


@pytest.mark.parametrize(
    "case",
    load_dataset(),
    ids=lambda case: case["id"],
)
def test_retrieval_evaluation(case):
    result = prepare_rag(case["question"], top_k=3)

    metrics = evaluate_sources(
        actual_sources=result["sources"],
        expected_sources=case["expected_sources"],
    )

    if not case["expected_sources"]:
        assert metrics["no_result_correct"] is True
    else:
        assert metrics["recall"] == 1.0


def test_source_precision_calculation():
    metrics = evaluate_sources(
        actual_sources=["parking.md", "dining.md", "checkin.md"],
        expected_sources=["parking.md"],
    )

    assert metrics["recall"] == 1.0
    assert metrics["precision"] == pytest.approx(1 / 3)


def test_unknown_question_metrics():
    metrics = evaluate_sources(
        actual_sources=[],
        expected_sources=[],
    )

    assert metrics["no_result_correct"] is True
    assert metrics["recall"] is None
    assert metrics["precision"] is None
