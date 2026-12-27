import pytest
import numpy as np
from unittest.mock import patch
from retrieval.semantic import search_semantic
from retrieval.keyword import search_keyword
from retrieval.loader import load_documents
from retrieval.hybrid import search_hybrid
from rag.pipeline import prepare_rag
from rag.llm import generate_answer

def test_semantic_search_loads_only_requested_tenant():
    with patch(
        "retrieval.semantic.load_documents",
        return_value=[],
    ) as loader:
        results = search_semantic(
            "When is check-in?",
            tenant_id="hotel-a",
        )

    loader.assert_called_once_with(
        tenant_id="hotel-a",
    )
    assert results == []


def test_keyword_search_loads_only_requested_tenant():
    with patch(
        "retrieval.keyword.load_documents",
        return_value=[],
    ) as loader:
        results = search_keyword(
            "When is check-in?",
            tenant_id="hotel-b",
        )

    loader.assert_called_once_with(
        tenant_id="hotel-b",
    )
    assert results == []


def test_loader_reads_only_requested_tenant(tmp_path):
    knowledge = tmp_path / "knowledge"

    hotel_a = knowledge / "tenants" / "hotel-a"
    hotel_b = knowledge / "tenants" / "hotel-b"

    hotel_a.mkdir(parents=True)
    hotel_b.mkdir(parents=True)

    (hotel_a / "checkin.md").write_text(
        "# Check-in\n\nHotel A check-in is 3 PM.",
        encoding="utf-8",
    )

    (hotel_b / "checkin.md").write_text(
        "# Check-in\n\nHotel B check-in is 5 PM.",
        encoding="utf-8",
    )

    with patch(
        "retrieval.loader.KNOWLEDGE_DIR",
        knowledge,
    ):
        documents = load_documents(
            tenant_id="hotel-a",
        )

    assert len(documents) == 1
    assert documents[0]["source"] == "checkin.md"
    assert "Hotel A check-in is 3 PM." in (
        documents[0]["content"]
    )

    assert all(
        "Hotel B" not in document["content"]
        for document in documents
    )





@pytest.mark.parametrize(
    "invalid_id",
    [
        "",
        "../hotel-b",
        "../../knowledge",
        "hotel/a",
        "hotel\\b",
        ".",
        "..",
        "hotel a",
        123,
    ],
)
def test_loader_rejects_invalid_tenant_ids(invalid_id):
    with pytest.raises(
        ValueError,
        match="Invalid tenant ID",
    ):
        load_documents(tenant_id=invalid_id)


def test_unknown_tenant_returns_no_documents(tmp_path):
    knowledge = tmp_path / "knowledge"
    hotel_a = knowledge / "tenants" / "hotel-a"

    hotel_a.mkdir(parents=True)

    (hotel_a / "private.md").write_text(
        "Hotel A confidential information",
        encoding="utf-8",
    )

    with patch(
        "retrieval.loader.KNOWLEDGE_DIR",
        knowledge,
    ):
        documents = load_documents(
            tenant_id="unknown-hotel",
        )

    assert documents == []


def test_hybrid_search_scopes_both_retrievers():
    with (
        patch(
            "retrieval.hybrid.search_semantic",
            return_value=[],
        ) as semantic,
        patch(
            "retrieval.hybrid.search_keyword",
            return_value=[],
        ) as keyword,
    ):
        results = search_hybrid(
            "When is check-in?",
            tenant_id="hotel-a",
        )

    semantic.assert_called_once_with(
        "When is check-in?",
        top_k=9,
        tenant_id="hotel-a",
    )

    # Semantic retrieval returned no relevant chunks,
    # so hybrid search must stop before keyword search.
    keyword.assert_not_called()

    assert results == []


def test_hybrid_scopes_semantic_and_keyword_results():
    hotel_a_chunk = {
        "id": "hotel-a-checkin-1",
        "source": "checkin.md",
        "content": "Hotel A check-in starts at 3 PM.",
        "score": 0.9,
    }

    with (
        patch(
            "retrieval.hybrid.search_semantic",
            return_value=[hotel_a_chunk],
        ) as semantic,
        patch(
            "retrieval.hybrid.search_keyword",
            return_value=[hotel_a_chunk],
        ) as keyword,
    ):
        results = search_hybrid(
            "When is check-in?",
            tenant_id="hotel-a",
        )

    semantic.assert_called_once_with(
        "When is check-in?",
        top_k=9,
        tenant_id="hotel-a",
    )

    keyword.assert_called_once_with(
        "When is check-in?",
        top_k=9,
        tenant_id="hotel-a",
    )

    assert len(results) == 1
    assert results[0]["source"] == "checkin.md"
    assert "Hotel A check-in" in results[0]["content"]


def test_rag_pipeline_scopes_semantic_retrieval():
    with patch(
        "rag.pipeline.search_semantic",
        return_value=[],
    ) as semantic:
        result = prepare_rag(
            "When is check-in?",
            tenant_id="hotel-a",
            retrieval_mode="semantic",
        )

    semantic.assert_called_once_with(
        "When is check-in?",
        top_k=3,
        tenant_id="hotel-a",
    )

    assert result["sources"] == []
    assert result["context"] == ""


def test_rag_pipeline_scopes_hybrid_retrieval():
    with (
        patch(
            "rag.pipeline.search_hybrid",
            return_value=[],
        ) as hybrid,
        patch(
            "rag.pipeline.rerank_chunks",
            return_value=[],
        ),
    ):
        result = prepare_rag(
            "When is check-in?",
            tenant_id="hotel-b",
            retrieval_mode="hybrid",
        )

    hybrid.assert_called_once_with(
        "When is check-in?",
        top_k=9,
        tenant_id="hotel-b",
    )

    assert result["sources"] == []
    assert result["context"] == ""


def test_generate_answer_passes_tenant_to_pipeline():
    with patch(
        "rag.llm.prepare_rag",
        return_value={
            "prompt": "",
            "context": "",
            "sources": [],
        },
    ) as prepare_mock:
        result = generate_answer(
            "When is check-in?",
            tenant_id="hotel-a",
        )

    prepare_mock.assert_called_once_with(
        "When is check-in?",
        tenant_id="hotel-a",
    )

    assert result["sources"] == []
    assert result["answer"] == (
        "I could not find that information."
    )


def test_two_hotels_never_share_rag_context(tmp_path):
    knowledge = tmp_path / "knowledge"

    hotel_a = knowledge / "tenants" / "hotel-a"
    hotel_b = knowledge / "tenants" / "hotel-b"

    hotel_a.mkdir(parents=True)
    hotel_b.mkdir(parents=True)

    (hotel_a / "checkin.md").write_text(
        "# Check-in\n\nHotel A secret check-in code ALPHA.",
        encoding="utf-8",
    )

    (hotel_b / "checkin.md").write_text(
        "# Check-in\n\nHotel B secret check-in code BRAVO.",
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
        result_a = prepare_rag(
            "When is check-in?",
            tenant_id="hotel-a",
        )

        result_b = prepare_rag(
            "When is check-in?",
            tenant_id="hotel-b",
        )

    assert "ALPHA" in result_a["context"]
    assert "BRAVO" not in result_a["context"]
    assert "BRAVO" not in result_a["prompt"]

    assert "BRAVO" in result_b["context"]
    assert "ALPHA" not in result_b["context"]
    assert "ALPHA" not in result_b["prompt"]

    assert result_a["sources"] == ["checkin.md"]
    assert result_b["sources"] == ["checkin.md"]


def test_hybrid_rag_keeps_hotel_documents_separate(tmp_path):
    knowledge = tmp_path / "knowledge"

    hotel_a = knowledge / "tenants" / "hotel-a"
    hotel_b = knowledge / "tenants" / "hotel-b"

    hotel_a.mkdir(parents=True)
    hotel_b.mkdir(parents=True)

    (hotel_a / "checkin.md").write_text(
        "# Check-in\n\nHotel A check-in code ALPHA at 3 PM.",
        encoding="utf-8",
    )

    (hotel_b / "checkin.md").write_text(
        "# Check-in\n\nHotel B check-in code BRAVO at 5 PM.",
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
        result_a = prepare_rag(
            "What is the check-in code?",
            tenant_id="hotel-a",
            retrieval_mode="hybrid",
        )

        result_b = prepare_rag(
            "What is the check-in code?",
            tenant_id="hotel-b",
            retrieval_mode="hybrid",
        )

    assert "ALPHA" in result_a["context"]
    assert "BRAVO" not in result_a["context"]
    assert "BRAVO" not in result_a["prompt"]

    assert "BRAVO" in result_b["context"]
    assert "ALPHA" not in result_b["context"]
    assert "ALPHA" not in result_b["prompt"]

    assert result_a["sources"] == ["checkin.md"]
    assert result_b["sources"] == ["checkin.md"]

