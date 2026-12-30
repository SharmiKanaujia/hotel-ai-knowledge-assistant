
import os
from unittest.mock import patch

from retrieval.semantic import (
    get_embedding_model,
    search_semantic,
)


MODEL_NAME = os.getenv(
    "EMBEDDING_MODEL_NAME",
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
)

os.environ["EMBEDDING_MODEL_NAME"] = MODEL_NAME
get_embedding_model.cache_clear()

print(f"\nEmbedding model: {MODEL_NAME}")


documents = [
    {
        "source": "checkin.md",
        "content": (
            "# Check-in\n\n"
            "Hotel check-in begins at 3 PM."
        ),
    },
    {
        "source": "breakfast.md",
        "content": (
            "# Breakfast\n\n"
            "Breakfast is served from 7 AM to 10 AM."
        ),
    },
    {
        "source": "parking.md",
        "content": (
            "# Parking\n\n"
            "Parking is available beside the lobby."
        ),
    },
]

questions = [
    ("English check-in", "What time does check-in start?"),
    ("Japanese check-in", "チェックインは何時からですか？"),
    ("Japanese breakfast", "朝食は何時からですか？"),
    ("Japanese parking", "駐車場はどこですか？"),
    ("Japanese pool", "ホテルにプールはありますか？"),
    ("English free breakfast", "Is breakfast free?"),
    ("Japanese early check-in", "午前10時に早めにチェックインできますか？"),
]

with patch(
    "retrieval.semantic.load_documents",
    return_value=documents,
):
    for label, question in questions:
        results = search_semantic(
            question,
            top_k=3,
            min_score=0.65,
            score_margin=0.10,
        )

        print(f"\nQuestion: {label}")

        for result in results:
            print(
                result["source"],
                "Score:",
                round(result["score"], 4),
            )

get_embedding_model.cache_clear()
