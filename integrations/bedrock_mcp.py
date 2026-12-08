import re
import json
import os

from mcp import Client
from mcp_server.server import mcp
from integrations.tenant_security import (
    TenantContext,
    authorize_tenant,
)
from mcp_server.tenant_server import create_tenant_mcp

MODEL_ID = os.getenv("BEDROCK_MODEL_ID", "amazon.nova-lite-v1:0")

TOOL_CONFIG = {
    "tools": [
        {
            "toolSpec": {
                "name": "check_room_availability",
                "description": (
                    "Check fictional hotel room availability "
                    "and prices. Read-only synthetic data."
                ),
                "inputSchema": {
                    "json": {
                        "type": "object",
                        "properties": {
                            "room_type": {
                                "type": "string",
                                "enum": ["standard", "deluxe", "suite"],
                            }
                        },
                        "required": ["room_type"],
                    }
                },
            }
        }
    ]
}


def extract_tool_data(result):
    if result.is_error:
        raise RuntimeError("MCP tool execution failed")

    if result.structured_content is not None:
        return result.structured_content

    for item in result.content:
        if item.type == "text":
            data = json.loads(item.text)
            if isinstance(data, dict):
                return data

    raise RuntimeError("No valid MCP tool response")

def clean_model_answer(text: str) -> str:
    """Remove model thinking markup from guest-facing text."""
    text = re.sub(
        r"<thinking>.*?</thinking>",
        "",
        text,
        flags=re.DOTALL | re.IGNORECASE,
    )
    return text.strip()

async def answer_with_tools(
    question: str,
    bedrock_client,
    tenant_context: TenantContext | None = None,
):
    if tenant_context is not None:
        authorize_tenant(
            tenant_context,
            tenant_context.tenant_id,
        )

        active_mcp = create_tenant_mcp(tenant_context)
    else:
        active_mcp = mcp
    messages = [
        {
            "role": "user",
            "content": [{"text": question}],
        }
    ]

    # STEP 1: Ask Bedrock whether it needs a tool.
    response = bedrock_client.converse(
        modelId=MODEL_ID,
        messages=messages,
        toolConfig=TOOL_CONFIG,
        inferenceConfig={
            "maxTokens": 256,
            "temperature": 0,
        },
    )

    assistant_message = response["output"]["message"]
    messages.append(assistant_message)

    # STEP 2: Extract tool requests.
    tool_requests = [
        block["toolUse"]
        for block in assistant_message["content"]
        if "toolUse" in block
    ]

    # No tool needed: return the model's normal answer.
    if not tool_requests:
        answer = clean_model_answer(
            "".join(
                block.get("text", "")
                for block in assistant_message["content"]
            )
        )

        return {
            "answer": answer,
            "tool_used": None,
        }

    # Only one tool request is supported.
    if len(tool_requests) != 1:
        raise ValueError("Expected exactly one tool request")

    request = tool_requests[0]
    tool_name = request["name"]

    # STEP 3: Validate BEFORE connecting to MCP.
    if tool_name != "check_room_availability":
        raise ValueError("Tool not permitted")

    arguments = request["input"]

    if (
        not isinstance(arguments, dict)
        or set(arguments) != {"room_type"}
        or arguments["room_type"] not in (
            "standard",
            "deluxe",
            "suite",
        )
    ):
        raise ValueError("Invalid tool arguments")

    # STEP 4: Execute the approved tool through MCP.
    async with Client(active_mcp) as mcp_client:
        available = await mcp_client.list_tools()
        allowed = {tool.name for tool in available.tools}

        if tool_name not in allowed:
            raise ValueError("Tool not permitted")

        tool_result = await mcp_client.call_tool(
            tool_name,
            arguments,
        )

        data = extract_tool_data(tool_result)

    # MCP connection is now closed.

    # STEP 5: Return the MCP result to Bedrock.
    messages.append({
        "role": "user",
        "content": [{
            "toolResult": {
                "toolUseId": request["toolUseId"],
                "content": [{"json": data}],
            }
        }],
    })

    # STEP 6: Ask Bedrock to generate the final answer.
    final_response = bedrock_client.converse(
        modelId=MODEL_ID,
        messages=messages,
        toolConfig=TOOL_CONFIG,
        inferenceConfig={
            "maxTokens": 256,
            "temperature": 0,
        },
    )

    if final_response.get("stopReason") == "tool_use":
        raise ValueError("Additional tool requests are not supported")

    final_content = final_response["output"]["message"]["content"]

    answer = clean_model_answer(
        "".join(
            block.get("text", "")
            for block in final_content
        )
    )

    return {
        "answer": answer,
        "tool_used": tool_name,
        "tool_data": data,
    }
