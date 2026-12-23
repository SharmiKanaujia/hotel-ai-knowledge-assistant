import pytest
from unittest.mock import patch

from rag.pipeline import prepare_rag
from rag.llm import generate_answer

def test_prepare_rag_uses_hybrid_retrieval_and_reranking():
    candidates = [
        {
            "id": "parking-1",
            "source": "parking.md",
            "content": "Parking is beside the hotel lobby.",
        },
        {
            "id": "dining-1",
            "source": "dining.md",
            "content": "Breakfast is served from 7:00 am.",
        },
    ]

    ranked = [candidates[1], candidates[0]]

    with (
        patch(
            "rag.pipeline.search_hybrid",
            return_value=candidates,
        ) as hybrid,
        patch(
            "rag.pipeline.rerank_chunks",
            return_value=ranked,
        ) as reranker,
    ):
        result = prepare_rag(
            "What time is breakfast served?",
            top_k=1,
            retrieval_mode="hybrid",
        )

    hybrid.assert_called_once_with(
        "What time is breakfast served?",
        top_k=6,
    )
    reranker.assert_called_once_with(
        "What time is breakfast served?",
        candidates,
    )

    assert result["sources"] == ["dining.md"]
    assert "Breakfast is served" in result["context"]
    assert "Parking is beside" not in result["context"]


def test_generate_answer_uses_hybrid_when_enabled():
    with (
        patch.dict(
            "os.environ",
            {"RAG_RETRIEVAL_MODE": "hybrid"},
        ),
        patch(
            "rag.llm.prepare_rag",
            return_value={
                "question": "Where can I park?",
                "context": "",
                "prompt": "",
                "sources": [],
            },
        ) as prepare_mock,
    ):
        result = generate_answer("Where can I park?")

    prepare_mock.assert_called_once_with(
        "Where can I park?",
        retrieval_mode="hybrid",
    )

    assert result["answer"] == (
        "I could not find that information."
    )
    assert result["sources"] == []


def test_hybrid_rag_returns_no_sources_when_retrieval_is_empty():
    with patch(
        "rag.pipeline.search_hybrid",
        return_value=[],
    ) as hybrid, patch(
        "rag.pipeline.rerank_chunks",
        return_value=[],
    ) as reranker:

        result = prepare_rag(
            "Does the hotel have a swimming pool?",
            retrieval_mode="hybrid",
        )

    hybrid.assert_called_once()
    reranker.assert_called_once()

    assert result["sources"] == []
    assert result["context"] == ""
    assert (
        "I could not find that information."
        in result["prompt"]
    )


from unittest.mock import Mock


def test_hybrid_rag_does_not_cite_unsupported_answer():
    bedrock = Mock()

    bedrock.converse.return_value = {
        "output": {
            "message": {
                "content": [
                    {
                        "text": "I could not find that information."
                    }
                ]
            }
        }
    }

    with patch.dict(
        "os.environ",
        {"RAG_RETRIEVAL_MODE": "hybrid"},
    ), patch(
        "rag.llm.prepare_rag",
        return_value={
            "question": "Is breakfast free?",
            "context": (
                "Breakfast is available from "
                "7:00 AM to 10:00 AM."
            ),
            "prompt": (
                "Answer using only documented facts. "
                "Is breakfast free?"
            ),
            "sources": ["dining.md"],
        },
    ):
        result = generate_answer(
            "Is breakfast free?",
            client=bedrock,
        )

    assert result["answer"] == (
        "I could not find that information."
    )
    assert result["sources"] == []
    bedrock.converse.assert_called_once()


def test_generate_answer_defaults_to_semantic():
    with (
        patch.dict("os.environ", {}, clear=False),
        patch(
            "rag.llm.prepare_rag",
            return_value={
                "question": "Where can I park?",
                "context": "",
                "prompt": "",
                "sources": [],
            },
        ) as prepare_mock,
    ):
        import os
        os.environ.pop("RAG_RETRIEVAL_MODE", None)

        result = generate_answer("Where can I park?")

    prepare_mock.assert_called_once_with(
        "Where can I park?"
    )
    assert result["sources"] == []


def test_generate_answer_rejects_invalid_retrieval_mode():
    with (
        patch.dict(
            "os.environ",
            {"RAG_RETRIEVAL_MODE": "unknown"},
        ),
        patch("rag.llm.prepare_rag") as prepare_mock,
    ):
        with pytest.raises(
            ValueError,
            match="Unsupported RAG retrieval mode",
        ):
            generate_answer("Where can I park?")

    prepare_mock.assert_not_called()
