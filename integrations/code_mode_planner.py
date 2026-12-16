
import json
import os

from integrations.code_mode import (
    CodeModePlan,
    validate_code_mode_plan,
)


MODEL_ID = os.getenv(
    "BEDROCK_MODEL_ID",
    "amazon.nova-lite-v1:0",
)

PLANNER_INSTRUCTIONS = """
You are a planning component for a fictional hotel assistant.

Convert the user's request into a JSON execution plan.

Allowed operation:
- check_room_availability

Allowed room types:
- standard
- deluxe
- suite

Rules:
- Return only one valid JSON object.
- Use exactly one top-level field: operations.
- Each operation must contain only action and room_type.
- Include between 1 and 3 operations.
- Never include tenant IDs, credentials, or executable code.
- Do not invent new operations.
- If the request cannot be represented using allowed
  operations, return {"operations": []}.

Example:
{"operations": [
  {"action": "check_room_availability", "room_type": "deluxe"}
]}
"""


def generate_code_mode_plan(
    question: str,
    bedrock_client,
) -> CodeModePlan:
    """Generate and validate a bounded execution plan."""

    if not isinstance(question, str) or not question.strip():
        raise ValueError("Question is required")

    response = bedrock_client.converse(
        modelId=MODEL_ID,
        system=[{"text": PLANNER_INSTRUCTIONS}],
        messages=[
            {
                "role": "user",
                "content": [{"text": question}],
            }
        ],
        inferenceConfig={
            "maxTokens": 512,
            "temperature": 0,
        },
    )

    if response.get("stopReason") != "end_turn":
        raise ValueError("Incomplete planner response")

    content = response["output"]["message"]["content"]

    text_blocks = [
        block["text"]
        for block in content
        if isinstance(block, dict)
        and isinstance(block.get("text"), str)
    ]

    if len(text_blocks) != 1:
        raise ValueError("Invalid planner response")

    try:
        raw_plan = json.loads(text_blocks[0])
    except json.JSONDecodeError as exc:
        raise ValueError("Invalid planner JSON") from exc

    return validate_code_mode_plan(raw_plan)
