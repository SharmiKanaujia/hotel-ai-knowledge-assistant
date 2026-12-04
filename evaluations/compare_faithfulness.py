
import argparse
import json
from pathlib import Path

from evaluations.faithfulness_baseline import (
    evaluate_faithfulness,
)
from evaluations.faithfulness_judge import (
    judge_faithfulness,
)


DATASETS = [
    Path("evaluations/faithfulness_dataset.json"),
    Path("evaluations/faithfulness_challenge_dataset.json"),
]


def calculate_metrics(predictions):
    correct = sum(
        expected == predicted
        for expected, predicted in predictions
    )

    false_positives = sum(
        predicted and not expected
        for expected, predicted in predictions
    )

    false_negatives = sum(
        not predicted and expected
        for expected, predicted in predictions
    )

    return {
        "correct": correct,
        "total": len(predictions),
        "false_positives": false_positives,
        "false_negatives": false_negatives,
    }


def print_metrics(name, predictions):
    metrics = calculate_metrics(predictions)
    total = metrics["total"]

    accuracy = (
        metrics["correct"] / total
        if total else 0.0
    )

    print(f"\n=== {name} ===")
    print(f"Correct: {metrics['correct']}/{total}")
    print(f"Accuracy: {accuracy:.1%}")
    print(
        "Unsupported answers accepted:",
        metrics["false_positives"],
    )
    print(
        "Faithful answers rejected:",
        metrics["false_negatives"],
    )


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--live",
        action="store_true",
        help="Run real Bedrock inference (incurs AWS charges).",
    )

    parser.add_argument(
        "--profile",
        default="hotel-ai-dev",
    )

    parser.add_argument(
        "--region",
        default="ap-southeast-2",
    )

    args = parser.parse_args()

    client = None

    if args.live:
        import boto3

        session = boto3.Session(
            profile_name=args.profile,
            region_name=args.region,
        )

        client = session.client("bedrock-runtime")

    lexical_predictions = []
    bedrock_predictions = []
    bedrock_errors = 0

    for dataset_path in DATASETS:
        with dataset_path.open(encoding="utf-8") as file:
            cases = json.load(file)["cases"]

        print(f"\nDataset: {dataset_path.name}")

        for case in cases:
            expected = case["expected_faithful"]

            lexical = evaluate_faithfulness(
                case["context"],
                case["answer"],
            )["faithful"]

            lexical_predictions.append(
                (expected, lexical)
            )

            print(
                f"{case['id']}: "
                f"expected={expected} "
                f"lexical={lexical}",
                end="",
            )

            if client is not None:
                try:
                    result = judge_faithfulness(
                        case["context"],
                        case["answer"],
                        client,
                    )

                    prediction = result["faithful"]

                    bedrock_predictions.append(
                        (expected, prediction)
                    )

                    print(
                        f" bedrock={prediction} "
                        f"correct={prediction == expected}"
                    )

                except Exception as exc:
                    bedrock_errors += 1
                    print(
                        f" bedrock=ERROR "
                        f"({type(exc).__name__}: {exc})"
                    )
            else:
                print()

    print_metrics(
        "LEXICAL BASELINE",
        lexical_predictions,
    )

    if args.live:
        print_metrics(
            "BEDROCK NOVA LITE",
            bedrock_predictions,
        )
        print(f"Bedrock evaluation errors: {bedrock_errors}")

        if bedrock_errors:
            print(
                "Bedrock accuracy excludes cases that "
                "could not be evaluated."
            )
    else:
        print(
            "\nBedrock judge skipped. "
            "Use --live to enable real AWS inference."
        )


if __name__ == "__main__":
    main()
