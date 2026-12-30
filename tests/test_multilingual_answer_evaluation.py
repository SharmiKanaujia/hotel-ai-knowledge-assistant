
import pytest
from unittest.mock import Mock, patch

from rag.llm import generate_answer


@pytest.mark.parametrize(
    "question,answer,expected_sources",
    [
        (
            "チェックインは何時からですか？",
            "チェックインは15:00からです。",
            ["checkin.md"],
        ),
        (
            "朝食は何時から何時までですか？",
            "朝食は7:00 AMから10:00 AMまで提供されています。",
            ["dining.md"],
        ),
        (
            "プールは何時から使えますか？",
            "I could not find that information.",
            [],
        ),
        (
            "What time does the swimming pool open?",
            "I could not find that information.",
            [],
        ),
        (
            "Is room service available?",
            "I could not find that information.",
            [],
        ),
        (
            "スパはありますか？",
            "I could not find that information.",
            [],
        ),
        (
            "Is there a free airport shuttle?",
            "I could not find that information.",
            [],
        ),
        (
            "ペットと一緒に泊まれますか？",
            "I could not find that information.",
            [],
        ),
    ],
)
def test_multilingual_answer_evaluation(
    question,
    answer,
    expected_sources,
):
    fake_client = Mock()
    fake_client.converse.return_value = {
        "output": {
            "message": {
                "content": [{"text": answer}]
            }
        }
    }

    retrieved_sources = (
        ["checkin.md", "dining.md"]
        if expected_sources
        else ["checkin.md"]
    )

    with patch(
        "rag.llm.prepare_rag",
        return_value={
            "question": question,
            "context": "Hotel knowledge context",
            "prompt": "Answer using hotel knowledge only.",
            "sources": retrieved_sources,
        },
    ):
        result = generate_answer(
            question,
            client=fake_client,
        )

    assert result["answer"] == answer

    if expected_sources:
        assert set(expected_sources).issubset(
            set(result["sources"])
        )
    else:
        assert result["sources"] == []


def test_sources_represent_retrieved_context_not_verified_citations():
    """Current API returns retrieved sources, not claim-level citations."""

    fake_client = Mock()
    fake_client.converse.return_value = {
        "output": {
            "message": {
                "content": [
                    {"text": "Breakfast is served from 7 AM to 10 AM."}
                ]
            }
        }
    }

    with patch(
        "rag.llm.prepare_rag",
        return_value={
            "question": "When is breakfast served?",
            "context": "Hotel knowledge context",
            "prompt": "Answer using hotel knowledge only.",
            "sources": ["dining.md", "checkin.md"],
        },
    ):
        result = generate_answer(
            "When is breakfast served?",
            client=fake_client,
        )

    assert result["answer"] == (
        "Breakfast is served from 7 AM to 10 AM."
    )

    # Existing API contract: all retrieved context sources
    # are retained when the model provides an answer.
    assert result["sources"] == [
        "dining.md",
        "checkin.md",
    ]
