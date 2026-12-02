
from retrieval.hybrid import reciprocal_rank_fusion


def make_chunk(chunk_id):
    return {
        "id": chunk_id,
        "source": f"{chunk_id}.md",
        "content": f"Hotel information about {chunk_id}",
        "score": 0.9,
    }


def test_rrf_rewards_results_found_by_both_methods():
    semantic = [
        make_chunk("parking"),
        make_chunk("dining"),
    ]

    keyword = [
        make_chunk("dining"),
        make_chunk("checkin"),
    ]

    results = reciprocal_rank_fusion(
        semantic,
        keyword,
        top_k=3,
    )

    assert results[0]["id"] == "dining"
    assert set(results[0]["retrieved_by"]) == {
        "semantic",
        "keyword",
    }


def test_rrf_deduplicates_chunks():
    semantic = [
        make_chunk("parking"),
        make_chunk("parking"),
    ]

    keyword = [
        make_chunk("parking"),
    ]

    results = reciprocal_rank_fusion(
        semantic,
        keyword,
    )

    assert len(results) == 1
    assert results[0]["id"] == "parking"


def test_rrf_respects_top_k():
    semantic = [
        make_chunk("parking"),
        make_chunk("dining"),
    ]

    keyword = [
        make_chunk("checkin"),
    ]

    results = reciprocal_rank_fusion(
        semantic,
        keyword,
        top_k=2,
    )

    assert len(results) == 2


def test_rrf_empty_results():
    assert reciprocal_rank_fusion([], []) == []
    assert reciprocal_rank_fusion(
        [make_chunk("parking")],
        [],
        top_k=0,
    ) == []


from unittest.mock import patch

from retrieval.hybrid import search_hybrid


def test_hybrid_rejects_keyword_only_unknown_results():
    keyword_results = [
        make_chunk("irrelevant")
    ]

    with (
        patch(
            "retrieval.hybrid.search_semantic",
            return_value=[]
        ) as semantic_mock,
        patch(
            "retrieval.hybrid.search_keyword",
            return_value=keyword_results
        ) as keyword_mock,
    ):
        results = search_hybrid(
            "Does the hotel have a swimming pool?"
        )

    assert results == []
    semantic_mock.assert_called_once()
    keyword_mock.assert_not_called()


def test_hybrid_excludes_semantically_rejected_chunks():
    semantic_results = [
        make_chunk("dining")
    ]

    keyword_results = [
        make_chunk("irrelevant"),
        make_chunk("dining"),
    ]

    with (
        patch(
            "retrieval.hybrid.search_semantic",
            return_value=semantic_results
        ),
        patch(
            "retrieval.hybrid.search_keyword",
            return_value=keyword_results
        ),
    ):
        results = search_hybrid(
            "What time is breakfast served?"
        )

    assert len(results) == 1
    assert results[0]["id"] == "dining"
    assert set(results[0]["retrieved_by"]) == {
        "semantic",
        "keyword",
    }
