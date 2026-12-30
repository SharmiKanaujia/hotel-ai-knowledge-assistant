
import os

from retrieval.semantic import (
    get_embedding_model,
    search_semantic,
)

MODEL_NAME = "BAAI/bge-small-en-v1.5"

os.environ["EMBEDDING_MODEL_NAME"] = MODEL_NAME
get_embedding_model.cache_clear()

cases = [
    (
        "CHUNK002",
        "Where can I have breakfast?",
        "dining.md#chunk-2",
    ),
    (
        "CHALLENGE001",
        "Where can guests eat in the morning?",
        "dining.md#chunk-2",
    ),
    (
        "CHALLENGE004",
        "What is the latest time to leave my room?",
        "checkin.md#chunk-2",
    ),
    (
        "CHALLENGE005",
        "At what hour can I enter my room?",
        "checkin.md#chunk-1",
    ),
]

for case_id, question, expected in cases:
    print(f"\n{case_id}: {question}")
    print(f"Expected: {expected}")

    results = search_semantic(
        question,
        top_k=20,
        min_score=-1.0,
        score_margin=2.0,
    )

    for rank, chunk in enumerate(results[:5], start=1):
        marker = (
            "CORRECT"
            if chunk["id"] == expected
            else ""
        )

        print(
            f"{rank}. {chunk['id']} "
            f"score={chunk['score']:.4f} "
            f"{marker}"
        )

get_embedding_model.cache_clear()
