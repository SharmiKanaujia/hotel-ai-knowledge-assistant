
from evaluations.evaluate import load_dataset, evaluate_sources
from retrieval.semantic import search_semantic
from retrieval.keyword import search_keyword
from retrieval.hybrid import search_hybrid


RETRIEVERS = {
    "Semantic": search_semantic,
    "BM25": search_keyword,
    "Hybrid": search_hybrid,
}


def main():
    cases = load_dataset()
    summaries = {}

    for name, search_function in RETRIEVERS.items():
        recalls = []
        precisions = []
        unknown_results = []

        print(f"\n===== {name} =====")

        for case in cases:
            chunks = search_function(
                case["question"],
                top_k=3,
            )

            # Evaluate document sources, not individual chunks.
            sources = list(dict.fromkeys(
                chunk["source"] for chunk in chunks
            ))

            metrics = evaluate_sources(
                sources,
                case["expected_sources"],
            )

            print(
                f"{case['id']}: "
                f"expected={case['expected_sources']} "
                f"actual={sources}"
            )

            if metrics["no_result_correct"] is not None:
                unknown_results.append(
                    metrics["no_result_correct"]
                )
            else:
                recalls.append(metrics["recall"])
                precisions.append(metrics["precision"])

        average_recall = (
            sum(recalls) / len(recalls) if recalls else 0.0
        )

        average_precision = (
            sum(precisions) / len(precisions)
            if precisions else 0.0
        )

        unknown_accuracy = (
            sum(unknown_results) / len(unknown_results)
            if unknown_results else None
        )

        summaries[name] = (
            average_recall,
            average_precision,
            unknown_accuracy,
        )

    print("\n===== FINAL COMPARISON =====")
    print(
        f"{'Retriever':<12} "
        f"{'Recall@3':<12} "
        f"{'Precision':<12} "
        f"{'No-result'}"
    )

    for name, metrics in summaries.items():
        recall, precision, unknown_accuracy = metrics

        unknown_text = (
            f"{unknown_accuracy:.1%}"
            if unknown_accuracy is not None
            else "N/A"
        )

        print(
            f"{name:<12} "
            f"{recall:<12.1%} "
            f"{precision:<12.1%} "
            f"{unknown_text}"
        )


if __name__ == "__main__":
    main()
