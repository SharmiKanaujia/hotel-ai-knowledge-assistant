import sys
import json
from pathlib import Path

from retrieval.semantic import search_semantic
from retrieval.hybrid import search_hybrid
from retrieval.reranker import rerank_chunks


DEFAULT_DATASET_PATH = (
    Path(__file__).resolve().parent
    / "chunk_golden_dataset.json"
)
TOP_K = 3


def evaluate_results(results, expected_ids):
    retrieved_ids = [
        chunk["id"] for chunk in results
    ]

    for rank, chunk_id in enumerate(
        retrieved_ids, start=1
    ):
        if chunk_id in expected_ids:
            return {
                "hit": 1,
                "reciprocal_rank": 1 / rank,
            }

    return {
        "hit": 0,
        "reciprocal_rank": 0.0,
    }


def main():
    dataset_path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else DEFAULT_DATASET_PATH
    )

    dataset = json.loads(
        dataset_path.read_text(encoding="utf-8")
    )
    cases = dataset["cases"]

    totals = {
        "semantic": {"hits": 0, "rr": 0.0},
        "hybrid": {"hits": 0, "rr": 0.0},
    }

    print("Retrieval evaluation")
    print("Dataset:", dataset["dataset_version"])
    print("Cases:", len(cases))

    for case in cases:
        question = case["question"]
        expected = set(case["expected_chunk_ids"])

        semantic_results = search_semantic(
            question,
            top_k=TOP_K,
        )

        hybrid_candidates = search_hybrid(
            question,
            top_k=max(TOP_K * 3, 6),
        )
        hybrid_results = rerank_chunks(
            question,
            hybrid_candidates,
        )[:TOP_K]

        print(f"\n{case['id']}: {question}")

        for mode, results in (
            ("semantic", semantic_results),
            ("hybrid", hybrid_results),
        ):
            scores = evaluate_results(
                results, expected
            )
            totals[mode]["hits"] += scores["hit"]
            totals[mode]["rr"] += scores[
                "reciprocal_rank"
            ]

            print(
                f"  {mode}: "
                f"IDs={[c['id'] for c in results]}, "
                f"hit={scores['hit']}, "
                f"RR={scores['reciprocal_rank']:.3f}"
            )

    print("\nFINAL RESULTS")

    for mode, scores in totals.items():
        count = len(cases)

        print(
            f"{mode.upper()}: "
            f"Recall@3={scores['hits'] / count:.2%}, "
            f"MRR@3={scores['rr'] / count:.3f}"
        )


if __name__ == "__main__":
    main()
