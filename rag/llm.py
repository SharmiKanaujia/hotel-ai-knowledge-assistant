import json
import time
import logging
from integrations.bedrock_observability import build_bedrock_metrics
import os
import boto3

from rag.pipeline import prepare_rag


def generate_answer(question: str, client=None):
    # Find relevant hotel information

    retrieval_mode = os.getenv(
        "RAG_RETRIEVAL_MODE", "semantic"
    ).strip().lower()

    if retrieval_mode == "hybrid":
        rag_data = prepare_rag(
            question,
            retrieval_mode="hybrid",
        )
    elif retrieval_mode == "semantic":
        # Preserve the existing call for backward compatibility.
        rag_data = prepare_rag(question)
    else:
        raise ValueError("Unsupported RAG retrieval mode")

    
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

    start = time.perf_counter()
    response = client.converse(
        modelId=model_id,
        messages=[
            {
                "role": "user",
                "content": [
                    {"text": rag_data["prompt"]}
                ]
            }
        ],
        inferenceConfig={
            "maxTokens": 256,
            "temperature": 0
        }
    )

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
