
import os
import numpy as np

from retrieval.semantic import get_embedding_model

MODEL_NAME = (
    "sentence-transformers/"
    "paraphrase-multilingual-MiniLM-L12-v2"
)

os.environ["EMBEDDING_MODEL_NAME"] = MODEL_NAME
get_embedding_model.cache_clear()

model = get_embedding_model()

documents = [
    "Hotel check-in begins at 3 PM.",
    "Breakfast is served from 7 AM to 10 AM.",
    "Parking is available beside the lobby.",
]

questions = [
    "What time does check-in start?",
    "チェックインは何時からですか？",
    "朝食は何時からですか？",
    "駐車場はどこですか？",
]

doc_vectors = np.array(
    list(model.passage_embed(documents))
)

print("Model:", MODEL_NAME)
print("Embedding dimensions:", doc_vectors.shape[1])

for question in questions:
    query_vector = np.array(
        list(model.query_embed(question))[0]
    )

    similarities = (
        doc_vectors @ query_vector
        / (
            np.linalg.norm(doc_vectors, axis=1)
            * np.linalg.norm(query_vector)
        )
    )

    best = int(np.argmax(similarities))

    print("\nQuestion:", question)
    print("Best match:", documents[best])
    print("Similarity:", round(float(similarities[best]), 4))
