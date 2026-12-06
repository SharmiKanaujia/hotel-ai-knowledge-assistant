
from collections import Counter

from evaluations.faithfulness_judge import judge_faithfulness


def evaluate_consistency(
    context: str,
    answer: str,
    bedrock_client,
    runs: int = 5,
) -> dict:
    """Measure agreement across repeated judge evaluations."""

    if runs < 2:
        raise ValueError("At least 2 runs are required.")

    verdicts = []
    reasons = []

    for _ in range(runs):
        result = judge_faithfulness(
            context,
            answer,
            bedrock_client,
        )

        verdicts.append(result["faithful"])
        reasons.append(result["reason"])

    counts = Counter(verdicts)

    majority_count = max(counts.values())

    majority_verdict = (
        True
        if counts[True] > counts[False]
        else False
        if counts[False] > counts[True]
        else None
    )

    agreement = majority_count / runs

    return {
        "runs": runs,
        "verdicts": verdicts,
        "reasons": reasons,
        "majority_verdict": majority_verdict,
        "agreement": agreement,
        "unanimous": majority_count == runs,
    }