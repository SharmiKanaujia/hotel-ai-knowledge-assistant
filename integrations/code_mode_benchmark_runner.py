import json
from pathlib import Path
from statistics import mean

from integrations.code_mode_benchmark import benchmark_workflows


def _sum_metric(results: list[dict], workflow: str, metric: str):
    """Sum a metric, preserving unknown measurements."""

    values = [
        result[workflow][metric]
        for result in results
    ]

    if any(value is None for value in values):
        return None

    return sum(values)


def _aggregate_workflow(
    results: list[dict],
    workflow: str,
) -> dict:
    """Aggregate performance and correctness metrics."""

    latencies = [
        result[workflow]["latency_ms"]
        for result in results
    ]

    correct_count = sum(
        result[f"{workflow}_correct"] is True
        for result in results
    )

    return {
        "average_latency_ms": mean(latencies),
        "correctness_rate": correct_count / len(results),
        "total_input_tokens": _sum_metric(
            results, workflow, "input_tokens"
        ),
        "total_output_tokens": _sum_metric(
            results, workflow, "output_tokens"
        ),
        "total_model_calls": _sum_metric(
            results, workflow, "model_calls"
        ),
    }


async def run_benchmark_trials(
    trials: int,
    question: str,
    tenant_context,
    traditional_client_factory,
    code_mode_client_factory,
    expected_data: dict,
) -> dict:
    """Run repeated benchmark trials and aggregate results."""

    if type(trials) is not int or not 1 <= trials <= 20:
        raise ValueError(
            "trials must be an integer between 1 and 20"
        )

    results = []


    for trial_index in range(trials):
        execution_order = (
            "traditional_first"
            if trial_index % 2 == 0
            else "code_mode_first"
        )

        traditional_client = traditional_client_factory()
        code_mode_client = code_mode_client_factory()

        result = await benchmark_workflows(
            question=question,
            tenant_context=tenant_context,
            traditional_client=traditional_client,
            code_mode_client=code_mode_client,
            expected_data=expected_data,
            execution_order=execution_order,
        )

        results.append({
            "trial_number": len(results) + 1,
            **result,
        })


    return {
        "trial_count": trials,
        "trials": results,
        "traditional": _aggregate_workflow(
            results, "traditional"
        ),
        "code_mode": _aggregate_workflow(
            results, "code_mode"
        ),
    }


def export_benchmark_report(
    report: dict,
    output_path: str | Path,
) -> None:
    """Export only approved benchmark metrics as JSON."""

    summary_fields = (
        "average_latency_ms",
        "correctness_rate",
        "total_input_tokens",
        "total_output_tokens",
        "total_model_calls",
    )

    trial_fields = (
        "latency_ms",
        "input_tokens",
        "output_tokens",
        "model_calls",
    )

    safe_report = {
        "trial_count": report["trial_count"],
        "traditional": {
            key: report["traditional"][key]
            for key in summary_fields
        },
        "code_mode": {
            key: report["code_mode"][key]
            for key in summary_fields
        },
        "trials": [],
    }

    for trial in report["trials"]:
        safe_trial = {
            "trial_number": trial["trial_number"],
            "execution_order": trial["execution_order"],
            "results_match": trial["results_match"],
            "traditional_correct": trial["traditional_correct"],
            "code_mode_correct": trial["code_mode_correct"],
            "traditional": {
                key: trial["traditional"][key]
                for key in trial_fields
            },
            "code_mode": {
                key: trial["code_mode"][key]
                for key in trial_fields
            },
        }

        safe_report["trials"].append(safe_trial)

    path = Path(output_path)

    path.write_text(
        json.dumps(safe_report, indent=2, allow_nan=False),
        encoding="utf-8",
    )

