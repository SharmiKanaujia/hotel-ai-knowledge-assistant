
import json

from evaluations.compare_retrieval import (
    DEFAULT_DATASET_PATH,
    TOP_K,
    evaluate_results,
)
from retrieval.hybrid import search_hybrid
from retrieval.reranker import rerank_chunks


def test_hybrid_retrieval_quality_gate():
    dataset = json.loads(
        DEFAULT_DATASET_PATH.read_text(encoding="utf-8")
    )
    cases = dataset["cases"]
    assert cases, "Evaluation dataset must not be empty"

    reciprocal_ranks = []
    hits = []

    for case in cases:
        candidates = search_hybrid(
            case["question"],
            top_k=max(TOP_K * 3, 6),
        )
        results = rerank_chunks(
            case["question"],
            candidates,
        )[:TOP_K]

        metrics = evaluate_results(
            results,
            set(case["expected_chunk_ids"]),
        )
        reciprocal_ranks.append(
            metrics["reciprocal_rank"]
        )
        hits.append(metrics["hit"])

    mrr_at_3 = sum(reciprocal_ranks) / len(cases)
    hit_rate_at_3 = sum(hits) / len(cases)

    assert hit_rate_at_3 == 1.0, (
        f"Hit Rate@3 dropped to {hit_rate_at_3:.3f}"
    )
    assert mrr_at_3 >= 0.90, (
        f"MRR@3 dropped to {mrr_at_3:.3f}"
    )
