
import json
from pathlib import Path

from evaluations.bedrock_client import create_bedrock_client
from evaluations.judge_consistency import evaluate_consistency


DATASET_PATH = (
    Path(__file__).parent / "faithfulness_challenge_dataset.json"
)

RUNS_PER_CASE = 3


def main():
    with DATASET_PATH.open(encoding="utf-8") as file:
        cases = json.load(file)["cases"]

    client = create_bedrock_client()

    total_cases = len(cases)
    correct_cases = 0
    completed_cases = 0
    inconsistent_cases = []
    tied_cases = []
    failed_cases = []
    total_successful_runs = 0
    total_failed_runs = 0

    for case in cases:
        print(f"\n=== {case['id']} ===")

        result = evaluate_consistency(
            context=case["context"],
            answer=case["answer"],
            bedrock_client=client,
            runs=RUNS_PER_CASE,
        )

        expected = case["expected_faithful"]
        predicted = result["majority_verdict"]

        total_successful_runs += result["successful_runs"]
        total_failed_runs += result["failed_runs"]

        print("Expected:", expected)
        print("Verdicts:", result["verdicts"])
        print("Majority verdict:", predicted)
        print("Agreement:", result["agreement"])
        print("Successful runs:", result["successful_runs"])
        print("Failed runs:", result["failed_runs"])

        if result["errors"]:
            print("Errors:", result["errors"])

        if result["failed_runs"] > 0:
            failed_cases.append(case["id"])

        if result["successful_runs"] == RUNS_PER_CASE:
            completed_cases += 1

            if predicted == expected:
                correct_cases += 1

            if not result["unanimous"]:
                inconsistent_cases.append(case["id"])

            if predicted is None:
                tied_cases.append(case["id"])

        else:
            print(
                "Case excluded from accuracy: "
                "not all evaluations succeeded."
            )

    print("\n=== OVERALL RELIABILITY REPORT ===")

    print("Total cases:", total_cases)
    print("Fully completed cases:", completed_cases)
    print("Correct majority verdicts:", correct_cases)

    if completed_cases:
        accuracy = correct_cases / completed_cases
        print(f"Majority accuracy: {accuracy:.1%}")
    else:
        print("Majority accuracy: N/A")

    print("Successful runs:", total_successful_runs)
    print("Failed runs:", total_failed_runs)

    print("Inconsistent cases:", inconsistent_cases)
    print("Tied cases:", tied_cases)
    print("Cases with failures:", failed_cases)


if __name__ == "__main__":
    main()
