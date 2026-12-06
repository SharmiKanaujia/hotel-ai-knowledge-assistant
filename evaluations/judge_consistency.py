from evaluations.bedrock_retry import call_with_retry
from collections import Counter

from evaluations.faithfulness_judge import judge_faithfulness



def evaluate_consistency(
    context: str,
    answer: str,
    bedrock_client,
    runs: int = 5,
) -> dict:
    """Measure agreement, including failed judge evaluations."""

    if not isinstance(runs, int) or isinstance(runs, bool) or runs < 2:
        raise ValueError("At least 2 integer runs are required.")

    verdicts = []
    reasons = []
    errors = []

    for run_number in range(1, runs + 1):
        try:
            result = call_with_retry(
                lambda: judge_faithfulness(
                    context,
                    answer,
                    bedrock_client,
                ),
                max_attempts=3,
                base_delay=1.0,
            )
        except Exception as exc:
            errors.append({
                "run": run_number,
                "type": type(exc).__name__,
                "message": str(exc),
            })
            continue

        verdicts.append(result["faithful"])
        reasons.append(result["reason"])

    successful_runs = len(verdicts)
    failed_runs = len(errors)

    if successful_runs:
        counts = Counter(verdicts)
        majority_count = max(counts.values())

        majority_verdict = (
            True
            if counts[True] > counts[False]
            else False
            if counts[False] > counts[True]
            else None
        )

        agreement = majority_count / successful_runs
    else:
        majority_verdict = None
        agreement = None

    return {
        "runs": runs,
        "successful_runs": successful_runs,
        "failed_runs": failed_runs,
        "verdicts": verdicts,
        "reasons": reasons,
        "errors": errors,
        "majority_verdict": majority_verdict,
        "agreement": agreement,
        "unanimous": (
            successful_runs > 0
            and failed_runs == 0
            and len(set(verdicts)) == 1
        ),
    }
