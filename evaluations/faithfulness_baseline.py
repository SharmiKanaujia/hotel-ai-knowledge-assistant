import argparse
import json
import re
from pathlib import Path


DATASET_PATH = (
    Path(__file__).parent / "faithfulness_dataset.json"
)

STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were",
    "at", "in", "on", "to", "for", "of", "and",
    "yes", "standard",
}


def tokenize(text: str) -> set[str]:
    """Extract meaningful words and numbers."""
    words = re.findall(
        r"[a-z0-9]+",
        text.lower(),
    )

    return {
        word for word in words
        if word not in STOPWORDS
    }


def evaluate_faithfulness(
    context: str,
    answer: str,
) -> dict:
    """Basic lexical support check, not semantic verification."""
    context_words = tokenize(context)

    sentences = [
        sentence.strip()
        for sentence in re.split(r"\.\s+", answer.strip())
        if sentence.strip()
    ]

    unsupported = []

    for sentence in sentences:
        clean_sentence = sentence.rstrip(".")

        # Explicitly acknowledging missing information is
        # permitted in this initial baseline.
        if re.search(
            r"\b(not specified|not provided|unknown)\b",
            clean_sentence.lower(),
        ):
            continue

        answer_words = tokenize(clean_sentence)

        if not answer_words.issubset(context_words):
            unsupported.append(clean_sentence)

    return {
        "faithful": len(unsupported) == 0,
        "unsupported_sentences": unsupported,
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

    correct = 0
    false_positives = 0
    false_negatives = 0

    print(f"Evaluating {len(cases)} faithfulness cases.\n")

    for case in cases:
        result = evaluate_faithfulness(
            case["context"],
            case["answer"],
        )

        predicted = result["faithful"]
        expected = case["expected_faithful"]
        passed = predicted == expected

        correct += int(passed)

        if predicted and not expected:
            false_positives += 1

        if not predicted and expected:
            false_negatives += 1

        print(
            f"{case['id']}: "
            f"expected={expected} "
            f"predicted={predicted} "
            f"correct={passed}"
        )

    accuracy = correct / len(cases) if cases else 0.0

    print("\n=== BASELINE RESULTS ===")
    print(f"Correct: {correct}/{len(cases)}")
    print(f"Accuracy: {accuracy:.1%}")
    print(f"Unsupported answers accepted: {false_positives}")
    print(f"Faithful answers rejected: {false_negatives}")


if __name__ == "__main__":
    main()

