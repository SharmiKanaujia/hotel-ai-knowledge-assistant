
import os

from rag.llm import generate_answer
from retrieval.semantic import get_embedding_model

model_name = os.getenv(
    "EMBEDDING_MODEL_NAME",
    "BAAI/bge-small-en-v1.5",
)

print(f"Embedding model: {model_name}")
print(
    "Retrieval mode:",
    os.getenv("RAG_RETRIEVAL_MODE", "semantic"),
)

get_embedding_model.cache_clear()


cases = [
    {
        "id": "JP_SUPPORTED_CHECKIN",
        "question": "チェックインは何時からですか？",
    },
    {
        "id": "JP_SUPPORTED_BREAKFAST",
        "question": "朝食は何時から何時までですか？",
    },
    {
        "id": "JP_UNSUPPORTED_POOL",
        "question": "プールは何時から使えますか？",
    },
    {
        "id": "EN_UNSUPPORTED_POOL",
        "question": "What time does the swimming pool open?",
    },
    {
        "id": "EN_UNSUPPORTED_ROOM_SERVICE",
        "question": "Is room service available?",
    },
    {
        "id": "JP_UNSUPPORTED_SPA",
        "question": "スパはありますか？",
    },
    {
        "id": "EN_UNSUPPORTED_SHUTTLE",
        "question": "Is there a free airport shuttle?",
    },
    {
        "id": "JP_UNSUPPORTED_PETS",
        "question": "ペットと一緒に泊まれますか？",
    },
]


for case in cases:
    print(f"\nCASE: {case['id']}")
    print(f"Question: {case['question']}")

    result = generate_answer(case["question"])

    print(f"Answer: {result['answer']}")
    print(f"Sources: {result['sources']}")
    print("-" * 50)
