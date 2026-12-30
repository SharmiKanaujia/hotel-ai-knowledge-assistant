import os
import numpy as np
from fastembed import TextEmbedding
from functools import lru_cache
from retrieval.loader import load_documents
from retrieval.chunker import chunk_documents


@lru_cache(maxsize=1)
def get_embedding_model():
    model_name = os.getenv(
        "EMBEDDING_MODEL_NAME",
        "BAAI/bge-small-en-v1.5",
    )

    return TextEmbedding(
        model_name=model_name,
    )


def search_semantic(
    question,
    top_k=3,
    min_score=0.65,
    score_margin=0.10,
    tenant_id=None,
):

    documents = (
        load_documents()
        if tenant_id is None
        else load_documents(tenant_id=tenant_id)
    )

    chunks = chunk_documents(documents)

    if not chunks:
        return []

    model = get_embedding_model()

    # Convert document chunks into numerical vectors

    model_name = os.getenv(
        "EMBEDDING_MODEL_NAME",
        "BAAI/bge-small-en-v1.5",
    ).strip()

    is_e5 = model_name == "intfloat/multilingual-e5-large"

    texts = [chunk["content"] for chunk in chunks]

    if is_e5:
        texts = [
            f"passage: {text}"
            for text in texts
        ]

    vectors = np.array(
        list(model.passage_embed(texts))
    )



    # Convert the guest's question into a vector

    query_text = (
        f"query: {question}"
        if is_e5
        else question
    )

    query_vector = np.asarray(
        list(model.query_embed(query_text))[0],
        dtype=float,
    )


    # Normalize document and query vectors.
    # Cosine similarity compares direction, not magnitude.
    vectors = np.asarray(vectors, dtype=float)

    document_norms = np.linalg.norm(
        vectors,
        axis=1,
    )
    query_norm = np.linalg.norm(query_vector)

    # Avoid division by zero for invalid embeddings.
    if query_norm == 0:
        return []

    valid_documents = document_norms > 0

    scores = np.zeros(len(vectors), dtype=float)

    scores[valid_documents] = (
        vectors[valid_documents] @ query_vector
    ) / (
        document_norms[valid_documents] * query_norm
    )


    # Find the highest-scoring chunks
    best_indices = np.argsort(scores)[::-1][:top_k]
        # No results above our minimum relevance score
    if len(best_indices) == 0:
        return []

    top_score = float(scores[best_indices[0]])

    if top_score < min_score:
        return []

    # Keep only strong matches close to the best result
    best_indices = [
        i for i in best_indices
        if float(scores[i]) >= min_score
        and top_score - float(scores[i]) <= score_margin
    ]
    return [
        {
            "id": chunks[int(i)]["id"],
            "source": chunks[int(i)]["source"],
            "score": float(scores[i]),
            "content": chunks[int(i)]["content"]
        }
        for i in best_indices
    ]


if __name__ == "__main__":
    results = search_semantic(
        "Where can I leave my car?"
    )

    for result in results:
        print(result["source"], round(result["score"], 3))