
from evaluations.faithfulness_baseline import (
    evaluate_faithfulness,
    tokenize,
)


def test_tokenize_removes_stopwords():
    assert tokenize("Parking is available.") == {
        "parking",
        "available",
    }


def test_supported_answer():
    result = evaluate_faithfulness(
        "Check-in begins at 3:00 PM.",
        "Check-in begins at 3:00 PM.",
    )

    assert result["faithful"] is True
    assert result["unsupported_sentences"] == []


def test_invented_parking_fee():
    result = evaluate_faithfulness(
        "Parking is available.",
        "Parking costs 2,000 JPY.",
    )

    assert result["faithful"] is False


def test_mixed_supported_and_unsupported_claims():
    result = evaluate_faithfulness(
        "Check-out is at 11:00 AM.",
        "Check-out is at 11:00 AM. Late checkout is free.",
    )

    assert result["faithful"] is False
    assert len(result["unsupported_sentences"]) == 1


def test_explicit_uncertainty():
    result = evaluate_faithfulness(
        "Check-in begins at 3:00 PM.",
        "Early check-in availability is not specified.",
    )

    assert result["faithful"] is True


def test_empty_answer():
    result = evaluate_faithfulness(
        "Parking is available.",
        "",
    )

    # No factual claims were made.
    assert result["faithful"] is True


def test_word_overlap_can_hide_contradiction():
    context = (
        "Check-in begins at 3:00 PM. "
        "Check-out is at 11:00 AM."
    )

    answer = "Check-in begins at 11:00 AM."

    result = evaluate_faithfulness(context, answer)

    # Document the current lexical baseline's weakness.
    assert result["faithful"] is True
