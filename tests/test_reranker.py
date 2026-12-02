
from retrieval.reranker import (
    get_question_intent,
    rerank_chunks,
)


def make_chunk(chunk_id, content):
    return {
        "id": chunk_id,
        "source": "hotel.md",
        "content": content,
        "score": 0.5,
    }


def test_question_intent():
    assert get_question_intent(
        "Where can I have breakfast?"
    ) == "location"

    assert get_question_intent(
        "What time is breakfast served?"
    ) == "time"

    assert get_question_intent(
        "When can I check in?"
    ) == "checkin"

    assert get_question_intent(
        "When must I check out?"
    ) == "checkout"


def test_reranker_prioritizes_location():
    chunks = [
        make_chunk(
            "hours",
            "Breakfast is available from 7:00 AM to 10:00 AM."
        ),
        make_chunk(
            "restaurant",
            "Breakfast is served in the hotel restaurant."
        ),
    ]

    results = rerank_chunks(
        "Where can I have breakfast?",
        chunks,
    )

    assert results[0]["id"] == "restaurant"


def test_reranker_prioritizes_time():
    chunks = [
        make_chunk(
            "restaurant",
            "Breakfast is served in the restaurant."
        ),
        make_chunk(
            "hours",
            "Breakfast is available from 7:00 AM to 10:00 AM."
        ),
    ]

    results = rerank_chunks(
        "What time is breakfast served?",
        chunks,
    )

    assert results[0]["id"] == "hours"


def test_reranker_preserves_candidates():
    chunks = [
        make_chunk("first", "Hotel information."),
        make_chunk("second", "Other information."),
    ]

    results = rerank_chunks("Hello", chunks)

    assert {item["id"] for item in results} == {
        "first",
        "second",
    }

    assert len(results) == len(chunks)


def test_opening_hours_overrides_where():
    assert get_question_intent(
        "Where can I find information about breakfast opening hours?"
    ) == "time"

    chunks = [
        make_chunk(
            "restaurant",
            "Breakfast is served in the hotel restaurant.",
        ),
        make_chunk(
            "hours",
            "Breakfast is available from 7:00 AM to 10:00 AM.",
        ),
    ]

    results = rerank_chunks(
        "Where can I find information about breakfast opening hours?",
        chunks,
    )

    assert results[0]["id"] == "hours"


def test_breakfast_schedule_is_time_intent():
    question = "Where can I check the breakfast schedule?"

    assert get_question_intent(question) == "time"

    chunks = [
        make_chunk(
            "restaurant",
            "Breakfast is served in the hotel restaurant.",
        ),
        make_chunk(
            "hours",
            "Breakfast is available from 7:00 AM to 10:00 AM.",
        ),
    ]

    results = rerank_chunks(question, chunks)

    assert results[0]["id"] == "hours"


def test_checkout_time_not_treated_as_location():
    chunks = [
        make_chunk(
            "checkout",
            "Check-out is at 11:00 AM.",
        ),
        make_chunk(
            "restaurant",
            "Breakfast is served in the hotel restaurant.",
        ),
    ]

    results = rerank_chunks(
        "Where is breakfast served?",
        chunks,
    )

    assert results[0]["id"] == "restaurant"

