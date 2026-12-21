
import asyncio
import json
import os
from pathlib import Path

import boto3

from integrations.code_mode_benchmark_runner import (
    run_benchmark_trials,
    export_benchmark_report,
)
from integrations.tenant_security import TenantContext


PROFILE = "hotel-ai-dev"
REGION = "ap-southeast-2"
TRIALS = 2

EXPECTED_DATA = {
    "tenant_id": "hotel_tokyo",
    "room_type": "deluxe",
    "available_rooms": 3,
    "price_jpy": 18000,
    "currency": "JPY",
}


async def main():
    session = boto3.Session(
        profile_name=PROFILE,
        region_name=REGION,
    )

    model_id = os.getenv(
        "BEDROCK_MODEL_ID",
        "amazon.nova-lite-v1:0",
    )

    print("Live Bedrock benchmark")
    print("Model:", model_id)
    print("Region:", REGION)
    print("Trials:", TRIALS)

    report = await run_benchmark_trials(
        trials=TRIALS,
        question="How many deluxe rooms are available?",
        tenant_context=TenantContext("hotel_tokyo"),
        traditional_client_factory=lambda: session.client(
            "bedrock-runtime"
        ),
        code_mode_client_factory=lambda: session.client(
            "bedrock-runtime"
        ),
        expected_data=EXPECTED_DATA,
    )

    output_path = Path("reports/live_bedrock_benchmark.json")
    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    export_benchmark_report(
        report,
        output_path,
    )

    # Print only allowlisted aggregate metrics.
    for workflow in ("traditional", "code_mode"):
        print(f"\n{workflow.upper()}")
        print(
            json.dumps(
                report[workflow],
                indent=2,
            )
        )

    print("\nReport saved:", output_path)


if __name__ == "__main__":
    asyncio.run(main())
