
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from rag.pipeline import prepare_rag

DATASET_PATH = Path(__file__).parent / "golden_dataset.json"


def load_dataset():
    with DATASET_PATH.open(encoding="utf-8") as file:
        return json.load(file)["cases"]


def evaluate_sources(actual_sources, expected_sources):
    actual = set(actual_sources)
    expected = set(expected_sources)

    if not expected:
        return {
            "recall": None,
            "precision": None,
            "no_result_correct": len(actual) == 0,
        }

    recall = len(actual & expected) / len(expected)
    precision = len(actual & expected) / len(actual) if actual else 0.0

    return {
        "recall": recall,
        "precision": precision,
        "no_result_correct": None,
    }


def main():
    cases = load_dataset()
    recalls = []
    precisions = []
    no_result_results = []

    print(f"Loaded {len(cases)} evaluation case(s).")

    for case in cases:
        result = prepare_rag(case["question"], top_k=3)

        actual_sources = result["sources"]
        expected_sources = case["expected_sources"]

        metrics = evaluate_sources(actual_sources, expected_sources)

        print(f"\nCase: {case['id']}")
        print(f"Expected: {expected_sources}")
        print(f"Actual: {actual_sources}")

        if metrics["no_result_correct"] is not None:
            passed = metrics["no_result_correct"]
            no_result_results.append(passed)
            print(f"No-result accuracy: {'PASS' if passed else 'FAIL'}")
        else:
            recalls.append(metrics["recall"])
            precisions.append(metrics["precision"])
            print(f"Recall@3: {metrics['recall']:.1%}")
            print(f"Source precision: {metrics['precision']:.1%}")

    average_recall = sum(recalls) / len(recalls) if recalls else 0.0
    average_precision = sum(precisions) / len(precisions) if precisions else 0.0
    no_result_accuracy = (
        sum(no_result_results) / len(no_result_results)
        if no_result_results else None
    )

    print("\n=== EVALUATION SUMMARY ===")
    print(f"Average Recall@3: {average_recall:.1%}")
    print(f"Average source precision: {average_precision:.1%}")

    if no_result_accuracy is not None:
        print(f"No-result accuracy: {no_result_accuracy:.1%}")


if __name__ == "__main__":
    main()
