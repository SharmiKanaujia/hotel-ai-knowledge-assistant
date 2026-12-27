import os
def build_bedrock_metrics(
    response: dict,
    model_id: str,
    latency_ms: float,
) -> dict:
    """Extract safe inference metrics from a Bedrock response.

    Never include prompts, model answers, credentials,
    or retrieved hotel documents.
    """

    usage = response.get("usage") or {}

    input_tokens = usage.get("inputTokens")
    output_tokens = usage.get("outputTokens")
    total_tokens = usage.get("totalTokens")


    estimated_cost = None

    input_rate = os.getenv(
        "BEDROCK_INPUT_USD_PER_MILLION_TOKENS"
    )
    output_rate = os.getenv(
        "BEDROCK_OUTPUT_USD_PER_MILLION_TOKENS"
    )

    if (
        input_tokens is not None
        and output_tokens is not None
        and input_rate is not None
        and output_rate is not None
    ):
        input_price = float(input_rate)
        output_price = float(output_rate)

        if (
            input_price < 0
            or output_price < 0
            or not all(
                __import__("math").isfinite(value)
                for value in (input_price, output_price)
            )
        ):
            raise ValueError("Invalid Bedrock token pricing")

        estimated_cost = round(
            (
                input_tokens * input_price
                + output_tokens * output_price
            ) / 1_000_000,
            8,
        )


    return {
        "event": "bedrock_inference",
        "model_id": model_id,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": total_tokens,
        "latency_ms": round(latency_ms, 2),
        "estimated_cost_usd": estimated_cost,
    }
