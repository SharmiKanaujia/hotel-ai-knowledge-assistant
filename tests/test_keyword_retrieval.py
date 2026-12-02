
from retrieval.keyword import tokenize, search_keyword


def test_tokenize():
    result = tokenize("Breakfast starts at 7:00 AM!")

    assert result == [
        "breakfast", "starts", "at", "7", "00", "am"
    ]


def test_keyword_search_finds_breakfast():
    results = search_keyword(
        "What time does breakfast start?",
        top_k=3,
    )

    assert results
    assert any(
        result["source"] == "dining.md"
        for result in results
    )
    assert all(result["score"] > 0 for result in results)


def test_keyword_search_unknown_word():
    results = search_keyword(
        "xyznonexistenthotelword987",
        top_k=3,
    )

    assert results == []


def test_keyword_search_respects_top_k():
    results = search_keyword(
        "breakfast",
        top_k=1,
    )

    assert len(results) <= 1
