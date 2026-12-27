
from retrieval.semantic import search_semantic
from retrieval.keyword import search_keyword


def reciprocal_rank_fusion(
    semantic_results,
    keyword_results,
    top_k=3,
    rrf_k=60,
):
    """Combine two ranked retrieval lists using RRF."""
    if top_k <= 0:
        return []

    fused = {}

    for search_type, results in (
        ("semantic", semantic_results),
        ("keyword", keyword_results),
    ):
        seen = set()

        for rank, chunk in enumerate(results, start=1):
            chunk_id = chunk["id"]

            # Prevent duplicate chunks in a single result list
            # from receiving extra votes.
            if chunk_id in seen:
                continue

            seen.add(chunk_id)

            if chunk_id not in fused:
                fused[chunk_id] = {
                    "id": chunk_id,
                    "source": chunk["source"],
                    "content": chunk["content"],
                    "score": 0.0,
                    "retrieved_by": [],
                }

            fused[chunk_id]["score"] += 1 / (rrf_k + rank)
            fused[chunk_id]["retrieved_by"].append(search_type)

    ranked = sorted(
        fused.values(),
        key=lambda chunk: (-chunk["score"], chunk["id"]),
    )

    return ranked[:top_k]


def search_hybrid(
    question: str,
    top_k: int = 3,
    tenant_id: str | None = None,
):
    """Fuse keyword and semantic rankings with a relevance gate."""
    if top_k <= 0:
        return []

    candidate_k = max(top_k * 3, 6)

    semantic_kwargs = {"top_k": candidate_k}

    if tenant_id is not None:
        semantic_kwargs["tenant_id"] = tenant_id

    semantic_results = search_semantic(
        question,
        **semantic_kwargs,
    )

    # If semantic search finds nothing relevant,
    # do not allow keyword matches to force an answer.
    if not semantic_results:
        return []

    keyword_kwargs = {"top_k": candidate_k}

    if tenant_id is not None:
        keyword_kwargs["tenant_id"] = tenant_id

    keyword_results = search_keyword(
        question,
        **keyword_kwargs,
    )

    # Only include chunks accepted by semantic retrieval.
    eligible_ids = {
        chunk["id"] for chunk in semantic_results
    }

    filtered_keyword_results = [
        chunk
        for chunk in keyword_results
        if chunk["id"] in eligible_ids
    ]

    return reciprocal_rank_fusion(
        semantic_results,
        filtered_keyword_results,
        top_k=top_k,
    )


if __name__ == "__main__":
    results = search_hybrid(
        "What time does breakfast start?"
    )

    for result in results:
        print(
            result["source"],
            round(result["score"], 5),
            result["retrieved_by"],
        )
