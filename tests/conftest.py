
import pytest


@pytest.fixture(autouse=True)
def default_rag_test_environment(monkeypatch):
    """Keep default tests independent of terminal settings."""
    monkeypatch.setenv(
        "EMBEDDING_MODEL_NAME",
        "BAAI/bge-small-en-v1.5",
    )
    monkeypatch.setenv(
        "RAG_RETRIEVAL_MODE",
        "semantic",
    )
