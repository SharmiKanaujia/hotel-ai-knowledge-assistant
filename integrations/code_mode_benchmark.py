
from time import perf_counter

from integrations.bedrock_mcp import answer_with_tools
from integrations.code_mode_workflow import run_code_mode_question
from integrations.tenant_security import (
    TenantContext,
    authorize_tenant,
)



class MeteredBedrockClient:
    """Record model calls and reported token usage."""

    def __init__(self, client):
        self.client = client
        self.model_calls = 0
        self.input_tokens = 0
        self.output_tokens = 0

    def converse(self, **kwargs):
        response = self.client.converse(**kwargs)
        self.model_calls += 1

        usage = response.get("usage")

        if not isinstance(usage, dict):
            self.input_tokens = None
            self.output_tokens = None
            return response

        input_tokens = usage.get("inputTokens")
        output_tokens = usage.get("outputTokens")

        if type(input_tokens) is not int or input_tokens < 0:
            self.input_tokens = None
        elif self.input_tokens is not None:
            self.input_tokens += input_tokens

        if type(output_tokens) is not int or output_tokens < 0:
            self.output_tokens = None
        elif self.output_tokens is not None:
            self.output_tokens += output_tokens

        return response



def _room_facts(data):
    """Extract comparable room availability fields."""
    return {
        "tenant_id": data["tenant_id"],
        "room_type": data["room_type"],
        "available_rooms": data["available_rooms"],
        "price_jpy": data["price_jpy"],
        "currency": data["currency"],
    }


def evaluate_benchmark_correctness(
    traditional_data: dict,
    code_mode_data: dict,
    expected_data: dict,
) -> dict:
    """Compare workflow agreement with independent expected data."""

    expected = _room_facts(expected_data)
    traditional = _room_facts(traditional_data)
    code_mode = _room_facts(code_mode_data)

    return {
        "results_match": traditional == code_mode,
        "traditional_correct": traditional == expected,
        "code_mode_correct": code_mode == expected,
    }



async def benchmark_workflows(
    question: str,
    tenant_context: TenantContext,
    traditional_client,
    code_mode_client,
    expected_data: dict,
    execution_order: str = "traditional_first",
) -> dict:
    """Compare tenant-scoped availability workflows."""

    if tenant_context is None:
        raise ValueError("Tenant context is required")

    authorize_tenant(
        tenant_context,
        tenant_context.tenant_id,
    )

    if execution_order not in (
        "traditional_first",
        "code_mode_first",
    ):
        raise ValueError("Invalid execution order")

    traditional_meter = MeteredBedrockClient(
        traditional_client
    )

    code_mode_meter = MeteredBedrockClient(
        code_mode_client
    )

    async def measure_traditional():
        start = perf_counter()

        result = await answer_with_tools(
            question,
            traditional_meter,
            tenant_context=tenant_context,
        )

        latency_ms = (perf_counter() - start) * 1000

        if result.get("tool_used") != "check_room_availability":
            raise ValueError(
                "Traditional workflow did not use room tool"
            )

        return result["tool_data"], latency_ms

    async def measure_code_mode():
        start = perf_counter()

        result = await run_code_mode_question(
            question,
            code_mode_meter,
            tenant_context,
        )

        latency_ms = (perf_counter() - start) * 1000

        results = result["results"]

        if len(results) != 1:
            raise ValueError(
                "Benchmark requires one Code Mode operation"
            )

        return results[0], latency_ms

    if execution_order == "traditional_first":
        traditional_data, traditional_ms = (
            await measure_traditional()
        )

        code_mode_data, code_mode_ms = (
            await measure_code_mode()
        )

    else:
        code_mode_data, code_mode_ms = (
            await measure_code_mode()
        )

        traditional_data, traditional_ms = (
            await measure_traditional()
        )

    evaluation = evaluate_benchmark_correctness(
        traditional_data=traditional_data,
        code_mode_data=code_mode_data,
        expected_data=expected_data,
    )

    return {
        **evaluation,
        "execution_order": execution_order,
        "traditional": {
            "room_data": traditional_data,
            "input_tokens": traditional_meter.input_tokens,
            "output_tokens": traditional_meter.output_tokens,
            "model_calls": traditional_meter.model_calls,
            "latency_ms": traditional_ms,
        },
        "code_mode": {
            "room_data": code_mode_data,
            "input_tokens": code_mode_meter.input_tokens,
            "output_tokens": code_mode_meter.output_tokens,
            "model_calls": code_mode_meter.model_calls,
            "latency_ms": code_mode_ms,
        },
    }
