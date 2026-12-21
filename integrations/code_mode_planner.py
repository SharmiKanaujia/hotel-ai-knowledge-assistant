
import json
import os
import re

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


    text = text_blocks[0].strip()

    # Accept plain JSON or one complete Markdown JSON fence.
    # Do not extract JSON from arbitrary surrounding prose.
    if text.startswith("```"):
        match = re.fullmatch(
            r"```(?:json)?[ \t]*\r?\n(.*?)\r?\n```",
            text,
            flags=re.DOTALL,
        )

        if match is None:
            raise ValueError("Invalid planner JSON fence")

        text = match.group(1).strip()

    try:
        raw_plan = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError("Invalid planner JSON") from exc


    return validate_code_mode_plan(raw_plan)


def test_planner_accepts_fenced_json():
    bedrock = Mock()

    bedrock.converse.return_value = {
        "stopReason": "end_turn",
        "output": {
            "message": {
                "role": "assistant",
                "content": [{
                    "text": (
                        "```json\n"
                        '{"operations":['
                        '{"action":"check_room_availability",'
                        '"room_type":"deluxe"}'
                        "]}\n"
                        "```"
                    )
                }],
            }
        },
    }

    plan = generate_code_mode_plan(
        "How many deluxe rooms are available?",
        bedrock,
    )

    assert len(plan.operations) == 1
    assert plan.operations[0].room_type == "deluxe"
    bedrock.converse.assert_called_once()
