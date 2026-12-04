
import json
from pathlib import Path

import boto3

from evaluations.faithfulness_judge import judge_faithfulness


DATASET_PATH = (
    Path(__file__).parent / "faithfulness_challenge_dataset.json"
)

SELECTED_IDS = {
    "FAITH_CH001",
    "FAITH_CH002",
    "FAITH_CH005",
    "FAITH_CH006",
}


def main():
    with DATASET_PATH.open(encoding="utf-8") as file:
        cases = json.load(file)["cases"]

    session = boto3.Session(
        profile_name="hotel-ai-dev",
        region_name="ap-southeast-2",
    )

    client = session.client("bedrock-runtime")

    correct = 0
    evaluated = 0

    for case in cases:
        if case["id"] not in SELECTED_IDS:
            continue

        print(f"\n=== {case['id']} ===")
        print("Expected:", case["expected_faithful"])

        try:
            result = judge_faithfulness(
                case["context"],
                case["answer"],
                client,
            )
        except Exception as exc:
            print("ERROR:", type(exc).__name__, str(exc))
            continue

        predicted = result["faithful"]
        expected = case["expected_faithful"]

        evaluated += 1
        correct += int(predicted == expected)

        print("Predicted:", predicted)
        print("Reason:", result["reason"])
        print("Correct:", predicted == expected)

    print("\n=== LIVE JUDGE RESULTS ===")
    print(f"Correct: {correct}/{evaluated}")
    print(f"Completed evaluations: {evaluated}/4")

    if evaluated:
        print(f"Accuracy: {correct / evaluated:.1%}")


if __name__ == "__main__":
    main()
