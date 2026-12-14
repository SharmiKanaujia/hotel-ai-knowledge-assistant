from mcp import Client
from mcp_server.tenant_server import create_tenant_mcp
from integrations.tenant_security import (
    TenantContext,
    authorize_tenant,
)
from integrations.bedrock_mcp import (
    extract_tool_data,
    format_verified_room_answer,
)
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CodeModeOperation(BaseModel):
    """One permitted operation in a Code Mode plan."""

    model_config = ConfigDict(extra="forbid", strict=True)

    action: Literal["check_room_availability"]
    room_type: Literal["standard", "deluxe", "suite"]


class CodeModePlan(BaseModel):
    """Validated, bounded plan of hotel tool operations."""

    model_config = ConfigDict(extra="forbid", strict=True)

    operations: list[CodeModeOperation] = Field(
        min_length=1,
        max_length=3,
    )


def validate_code_mode_plan(raw_plan: dict) -> CodeModePlan:
    """Reject unsupported plans before any tool executes."""
    return CodeModePlan.model_validate(raw_plan)


async def execute_code_mode_plan(
    raw_plan: dict,
    tenant_context: TenantContext,
) -> list[dict]:
    """Execute validated operations using tenant-scoped MCP."""

    # Fail closed before executing any operation.
    if tenant_context is None:
        raise ValueError("Tenant context is required")

    authorize_tenant(
        tenant_context,
        tenant_context.tenant_id,
    )

    # Validate the entire plan before any tool executes.
    plan = validate_code_mode_plan(raw_plan)


    tenant_mcp = create_tenant_mcp(tenant_context)
    results = []
    validation_error = None

    async with Client(tenant_mcp) as client:
        available = await client.list_tools()
        allowed = {tool.name for tool in available.tools}

        for operation in plan.operations:
            try:
                if operation.action not in allowed:
                    raise ValueError("Tool not permitted")

                tool_result = await client.call_tool(
                    operation.action,
                    {"room_type": operation.room_type},
                )

                data = extract_tool_data(tool_result)

                # Verify tenant identity.
                if (
                    not isinstance(data, dict)
                    or data.get("tenant_id")
                    != tenant_context.tenant_id
                ):
                    raise ValueError("Invalid tenant tool response")

                # Verify the returned room type.
                if data.get("room_type") != operation.room_type:
                    raise ValueError("Invalid room type in tool response")

                # Validate inventory data.
                format_verified_room_answer(data)

                results.append(data)

            except ValueError as exc:
                # Stop executing operations immediately.
                # Raise after MCP closes to avoid ExceptionGroup.
                validation_error = exc
                break

    # The MCP connection is now closed.
    if validation_error is not None:
        raise validation_error

    return results
