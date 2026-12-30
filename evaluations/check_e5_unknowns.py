
import os

from retrieval.semantic import (
    get_embedding_model,
    search_semantic,
)

os.environ["EMBEDDING_MODEL_NAME"] = (
    "intfloat/multilingual-e5-large"
)
get_embedding_model.cache_clear()

questions = [
    ("Japanese pool", "プールは何時から使えますか？"),
    ("English pool", "What time does the pool open?"),
    ("Japanese spa", "スパはありますか？"),
    ("English airport shuttle", "Is there a free airport shuttle?"),
    ("Japanese pet policy", "ペットと一緒に泊まれますか？"),
    ("English room service", "Is room service available?"),
    ("Japanese gym", "ジムはどこにありますか？"),
    ("English cancellation", "Can I cancel my booking for free?"),
]

for label, question in questions:
    results = search_semantic(
        question,
        top_k=3,
        min_score=-1.0,
        score_margin=2.0,
    )

    print(f"\n{label}: {question}")

    for result in results:
        print(
            f"  {result['id']}: "
            f"{result['score']:.4f}"
        )

    if results:
        top_score = results[0]["score"]
        print(f"  Top score: {top_score:.4f}")
