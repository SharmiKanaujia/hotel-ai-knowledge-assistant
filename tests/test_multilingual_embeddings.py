import numpy as np
import pytest
from unittest.mock import Mock
from retrieval.keyword import tokenize
from retrieval.semantic import search_semantic
from unittest.mock import patch
from retrieval.keyword import search_keyword
from rag.pipeline import prepare_rag
from retrieval.semantic import get_embedding_model


def test_multilingual_embedding_model_is_configurable():
    model_name = (
        "sentence-transformers/"
        "paraphrase-multilingual-MiniLM-L12-v2"
    )

    get_embedding_model.cache_clear()

    try:
        with (
            patch.dict(
                "os.environ",
                {"EMBEDDING_MODEL_NAME": model_name},
            ),
            patch(
                "retrieval.semantic.TextEmbedding",
            ) as embedding_class,
        ):
            get_embedding_model()

        embedding_class.assert_called_once_with(
            model_name=model_name,
        )
    finally:
        get_embedding_model.cache_clear()


def test_semantic_search_uses_cosine_similarity():
    chunks = [
        {
            "id": "checkin-1",
            "source": "checkin.md",
            "content": "Check-in starts at 3 PM.",
        },
        {
            "id": "parking-1",
            "source": "parking.md",
            "content": "Parking is beside the lobby.",
        },
    ]

    model = Mock()

    model.passage_embed.return_value = [
        np.array([4.0, 0.0]),
        np.array([0.0, 3.0]),
    ]

    model.query_embed.return_value = [
        np.array([2.0, 0.0])
    ]

    with (
        patch(
            "retrieval.semantic.chunk_documents",
            return_value=chunks,
        ),
        patch(
            "retrieval.semantic.load_documents",
            return_value=[],
        ),
        patch(
            "retrieval.semantic.get_embedding_model",
            return_value=model,
        ),
    ):
        results = search_semantic(
            "When is check-in?",
            top_k=2,
            min_score=0.65,
        )

    assert len(results) == 1
    assert results[0]["source"] == "checkin.md"
    assert results[0]["score"] == pytest.approx(1.0)


def test_japanese_keyword_tokenization():
    tokens = tokenize(
        "チェックインは何時からですか？"
    )

    assert len(tokens) > 0

    assert any(
        "チェックイン" in token
        for token in tokens
    )


def test_english_keyword_tokenization_remains_supported():
    tokens = tokenize(
        "What time is check-in?"
    )

    assert "check" in tokens
    assert "in" in tokens


def test_japanese_bm25_retrieves_correct_documents():
    documents = [
        {
            "source": "checkin.md",
            "content": (
                "# チェックイン\n\n"
                "チェックインは午後3時からです。"
            ),
        },
        {
            "source": "breakfast.md",
            "content": (
                "# 朝食\n\n"
                "朝食は午前7時からです。"
            ),
        },
        {
            "source": "parking.md",
            "content": (
                "# 駐車場\n\n"
                "駐車場はホテルの隣にあります。"
            ),
        },
    ]

    cases = [
        (
            "チェックインは何時からですか？",
            "checkin.md",
        ),
        (
            "朝食は何時からですか？",
            "breakfast.md",
        ),
        (
            "駐車場はどこですか？",
            "parking.md",
        ),
    ]

    with patch(
        "retrieval.keyword.load_documents",
        return_value=documents,
    ):
        for question, expected_source in cases:
            results = search_keyword(
                question,
                top_k=3,
            )

            assert results, (
                f"No results for: {question}"
            )

            assert results[0]["source"] == (
                expected_source
            ), (
                f"Wrong document for: {question}"
            )


def test_japanese_hybrid_rag_respects_tenant_isolation(
    tmp_path,
):
    knowledge = tmp_path / "knowledge"

    tokyo = knowledge / "tenants" / "hotel_tokyo"
    osaka = knowledge / "tenants" / "hotel_osaka"

    tokyo.mkdir(parents=True)
    osaka.mkdir(parents=True)

    (tokyo / "parking.md").write_text(
        "# 駐車場\n\n"
        "東京ホテルの駐車場はロビーの隣です。"
        " TOKYO_SECRET",
        encoding="utf-8",
    )

    (osaka / "parking.md").write_text(
        "# 駐車場\n\n"
        "大阪ホテルの駐車場は地下です。"
        " OSAKA_SECRET",
        encoding="utf-8",
    )

    class FakeEmbeddingModel:
        def passage_embed(self, texts):
            return [
                np.array([1.0, 0.0])
                for _ in texts
            ]

        def query_embed(self, question):
            return [np.array([1.0, 0.0])]

    with (
        patch(
            "retrieval.loader.KNOWLEDGE_DIR",
            knowledge,
        ),
        patch(
            "retrieval.semantic.get_embedding_model",
            return_value=FakeEmbeddingModel(),
        ),
    ):
        result = prepare_rag(
            "駐車場はどこですか？",
            tenant_id="hotel_tokyo",
            retrieval_mode="hybrid",
        )

    assert "TOKYO_SECRET" in result["context"]
    assert "OSAKA_SECRET" not in result["context"]
    assert "OSAKA_SECRET" not in result["prompt"]

    assert result["sources"] == ["parking.md"]


def test_e5_uses_query_and_passage_prefixes():
    model = Mock()

    model.passage_embed.return_value = [
        np.array([1.0, 0.0])
    ]
    model.query_embed.return_value = [
        np.array([1.0, 0.0])
    ]

    documents = [
        {
            "source": "checkin.md",
            "content": "Check-in starts at 3 PM.",
        }
    ]

    with (
        patch.dict(
            "os.environ",
            {
                "EMBEDDING_MODEL_NAME":
                    "intfloat/multilingual-e5-large",
            },
        ),
        patch(
            "retrieval.semantic.load_documents",
            return_value=documents,
        ),
        patch(
            "retrieval.semantic.get_embedding_model",
            return_value=model,
        ),
    ):
        results = search_semantic(
            "When is check-in?",
            min_score=0.0,
        )

    model.passage_embed.assert_called_once_with(
        ["passage: Check-in starts at 3 PM."]
    )

    model.query_embed.assert_called_once_with(
        "query: When is check-in?"
    )

    assert results[0]["source"] == "checkin.md"


def test_rag_prompt_supports_japanese_without_changing_refusal():
    from rag.pipeline import prepare_rag

    chunks = [
        {
            "id": "checkin.md#chunk-1",
            "source": "checkin.md",
            "content": "Check-in starts at 3 PM.",
            "score": 0.85,
        }
    ]

    with patch(
        "rag.pipeline.search_semantic",
        return_value=chunks,
    ):
        result = prepare_rag(
            "チェックインは何時からですか？"
        )

    prompt = result["prompt"]

    assert "same language as the guest" in prompt
    assert (
        'If the information is unavailable, reply exactly:'
        '\n'
        '"I could not find that information."'
    ) in prompt.replace("\n\n", "\n")


def test_japanese_unknown_answer_has_no_sources():
    from unittest.mock import Mock
    from rag.llm import generate_answer

    fake_client = Mock()
    fake_client.converse.return_value = {
        "output": {
            "message": {
                "content": [
                    {
                        "text": (
                            "I could not find that information."
                        )
                    }
                ]
            }
        }
    }

    retrieved_context = {
        "question": "プールは何時から使えますか？",
        "context": (
            "Source: checkin.md#chunk-1\n"
            "Check-in starts at 3 PM."
        ),
        "prompt": (
            "Use only hotel knowledge. "
            "The pool is not documented."
        ),
        "sources": ["checkin.md"],
    }

    with patch(
        "rag.llm.prepare_rag",
        return_value=retrieved_context,
    ):
        result = generate_answer(
            "プールは何時から使えますか？",
            client=fake_client,
        )

    assert result["answer"] == (
        "I could not find that information."
    )
    assert result["sources"] == []

    fake_client.converse.assert_called_once()
