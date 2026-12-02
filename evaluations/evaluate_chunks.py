import argparse
import json
from pathlib import Path

from retrieval.semantic import search_semantic
from retrieval.keyword import search_keyword
from retrieval.hybrid import search_hybrid
from retrieval.reranker import rerank_chunks

DATASET_PATH = (
    Path(__file__).parent / "chunk_golden_dataset.json"
)

def search_hybrid_reranked(question: str, top_k: int = 3):
    candidates = search_hybrid(question, top_k=top_k)

    return rerank_chunks(question, candidates)

RETRIEVERS = {
    "Semantic": search_semantic,
    "BM25": search_keyword,
    "Hybrid": search_hybrid,
    "Hybrid + Reranker": search_hybrid_reranked,
}


def evaluate_ranking(results, expected_ids, k=3):
    """Measure whether an expected answer chunk was retrieved."""
    ranked_ids = [chunk["id"] for chunk in results[:k]]
    expected = set(expected_ids)

    first_rank = next(
        (
            rank
            for rank, chunk_id in enumerate(ranked_ids, start=1)
            if chunk_id in expected
        ),
        None,
    )

    return {
        "hit_at_1": int(first_rank == 1),
        "hit_at_3": int(first_rank is not None),
        "reciprocal_rank": (
            1.0 / first_rank if first_rank else 0.0
        ),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--dataset",
        type=Path,
        default=DATASET_PATH,
    )
    args = parser.parse_args()

    with args.dataset.open(encoding="utf-8") as file:
        cases = json.load(file)["cases"]

    print(f"Evaluating {len(cases)} questions.")

    for name, retrieve in RETRIEVERS.items():
        hit1 = []
        hit3 = []
        reciprocal_ranks = []

        print(f"\n=== {name} ===")

        for case in cases:
            results = retrieve(case["question"], top_k=3)

            metrics = evaluate_ranking(
                results,
                case["expected_chunk_ids"],
            )

            hit1.append(metrics["hit_at_1"])
            hit3.append(metrics["hit_at_3"])
            reciprocal_ranks.append(
                metrics["reciprocal_rank"]
            )

            top_chunk = (
                results[0]["id"] if results else "NONE"
            )

            print(
                f"{case['id']}: "
                f"top={top_chunk} "
                f"hit@1={metrics['hit_at_1']}"
            )

        count = len(cases)

        print(f"\n{name} summary:")
        print(f"Hit@1: {sum(hit1) / count:.1%}")
        print(f"Hit@3: {sum(hit3) / count:.1%}")
        print(
            f"MRR@3: "
            f"{sum(reciprocal_ranks) / count:.3f}"
        )


if __name__ == "__main__":
    main()
