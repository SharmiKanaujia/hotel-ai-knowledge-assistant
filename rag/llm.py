import json
import time
import logging
from integrations.bedrock_observability import build_bedrock_metrics
import os
import boto3
from evaluations.bedrock_retry import call_with_retry
from rag.pipeline import prepare_rag
from botocore.exceptions import (
    ClientError,
    ConnectionClosedError,
    EndpointConnectionError,
    ReadTimeoutError,
)

from integrations.bedrock_retry import (
    call_with_retry,
    RETRYABLE_ERROR_CODES,
)

def generate_answer(
    question: str,
    client=None,
    tenant_id: str | None = None,
):
    # Find relevant hotel information

    retrieval_mode = os.getenv(
        "RAG_RETRIEVAL_MODE", "semantic"
    ).strip().lower()


    if retrieval_mode not in ("semantic", "hybrid"):
        raise ValueError("Unsupported RAG retrieval mode")

    retrieval_kwargs = {}

    if retrieval_mode == "hybrid":
        retrieval_kwargs["retrieval_mode"] = "hybrid"

    if tenant_id is not None:
        retrieval_kwargs["tenant_id"] = tenant_id

    rag_data = prepare_rag(
        question,
        **retrieval_kwargs,
    )


    
    # No relevant hotel documents found
    # Return immediately without calling AWS Bedrock
    if not rag_data["sources"]:
        return {
            "question": question,
            "answer": "I could not find that information.",
            "sources": []
        }

    # Use an existing client for tests, or create
    # a real AWS Bedrock client
    if client is None:
        client = boto3.client(
            "bedrock-runtime",
            region_name=os.getenv(
                "AWS_REGION", "ap-southeast-2"
            )
        )

    # Send our RAG prompt to the language model
    model_id = os.getenv(
        "BEDROCK_MODEL_ID",
        "amazon.nova-lite-v1:0",
    )


    fallback_model_id = os.getenv(
        "BEDROCK_FALLBACK_MODEL_ID", ""
    ).strip()

    # Build the grounded request once.
    # Both models must receive the same hotel context.
    messages = [
        {
            "role": "user",
            "content": [
                {"text": rag_data["prompt"]}
            ],
        }
    ]

    inference_config = {
        "maxTokens": 256,
        "temperature": 0,
    }

    def converse_with_model(selected_model):
        return client.converse(
            modelId=selected_model,
            messages=messages,
            inferenceConfig=inference_config,
        )

    start = time.perf_counter()

    try:
        response = call_with_retry(
            lambda: converse_with_model(model_id),
            max_attempts=3,
            base_delay=1.0,
        )

    except (
        ClientError,
        ConnectionClosedError,
        EndpointConnectionError,
        ReadTimeoutError,
    ) as exc:
        # Permanent AWS errors must not trigger fallback.
        if isinstance(exc, ClientError):
            error_code = exc.response.get(
                "Error", {}
            ).get("Code")

            if error_code not in RETRYABLE_ERROR_CODES:
                raise

        # Fallback is opt-in, not automatic.
        if (
            not fallback_model_id
            or fallback_model_id == model_id
        ):
            raise

        # Do not expose exception details or hotel data.
        logging.getLogger(__name__).warning(
            "Primary Bedrock model exhausted retries; "
            "attempting configured fallback"
        )

        response = call_with_retry(
            lambda: converse_with_model(
                fallback_model_id
            ),
            max_attempts=1,
            base_delay=0,
        )

        # Observability must identify the actual model.
        model_id = fallback_model_id



    latency_ms = (
        time.perf_counter() - start
    ) * 1000


    try:
        metrics = build_bedrock_metrics(
            response=response,
            model_id=model_id,
            latency_ms=latency_ms,
        )

        print(json.dumps(metrics))

    except Exception:
        # Observability must never break a successful
        # Bedrock response.
        # Avoid logging prompts, answers, or exception details.
        logging.getLogger(__name__).warning(
            "Bedrock observability failed"
        )


    # Extract the model's answer
    answer = "".join(
        block.get("text", "")
        for block in response["output"]["message"]["content"]
    ).strip()

    final_answer = answer or "I could not find that information."

    is_unknown = (
        final_answer.casefold().rstrip(" .!")
        == "i could not find that information"
    )

    return {
        "question": question,
        "answer": final_answer,
        "sources": [] if is_unknown else rag_data["sources"]
    }


if __name__ == "__main__":
    result = generate_answer(
        "Where can I leave my car?"
    )

    print(result)
