
import math
import re
from collections import Counter

from retrieval.loader import load_documents
from retrieval.chunker import chunk_documents


def tokenize(text: str) -> list[str]:
    """Convert text into lowercase searchable words."""
    return re.findall(r"[a-z0-9]+", text.lower())


def search_keyword(
    question: str,
    top_k: int = 3,
    tenant_id: str | None = None,
):
    """Rank hotel document chunks using BM25."""
    documents = (
        load_documents()
        if tenant_id is None
        else load_documents(tenant_id=tenant_id)
    )

    chunks = chunk_documents(documents)

    query_terms = set(tokenize(question))

    if not chunks or not query_terms:
        return []

    tokenized_docs = [
        tokenize(chunk["content"]) for chunk in chunks
    ]

    doc_count = len(chunks)
    average_length = sum(
        len(tokens) for tokens in tokenized_docs
    ) / doc_count

    if average_length == 0:
        return []

    document_frequency = Counter()

    for tokens in tokenized_docs:
        document_frequency.update(set(tokens))

    k1 = 1.5
    b = 0.75

    results = []

    for chunk, tokens in zip(chunks, tokenized_docs):
        frequencies = Counter(tokens)
        doc_length = len(tokens)
        score = 0.0

        for term in query_terms:
            frequency = frequencies[term]

            if frequency == 0:
                continue

            df = document_frequency[term]

            idf = math.log(
                1 + (doc_count - df + 0.5) / (df + 0.5)
            )

            numerator = frequency * (k1 + 1)
            denominator = frequency + k1 * (
                1 - b + b * doc_length / average_length
            )

            score += idf * numerator / denominator

        if score > 0:
            results.append({
                "id": chunk["id"],
                "source": chunk["source"],
                "content": chunk["content"],
                "score": score,
            })

    results.sort(
        key=lambda result: result["score"],
        reverse=True,
    )

    return results[:top_k]
