
from mcp.server import MCPServer
from mcp.types import CallToolResult, TextContent

from integrations.tenant_inventory import (
    get_tenant_room_availability,
)
from integrations.tenant_security import (
    TenantContext,
    authorize_tenant,
)



async def validate_tool_arguments(ctx, call_next):
    """Reject unexpected MCP tool arguments before execution."""

    if ctx.method == "tools/call":
        params = ctx.params

        if not isinstance(params, dict):
            raise ValueError("Invalid MCP request parameters.")

        if params.get("name") == "check_room_availability":
            arguments = params.get("arguments")

            if (
                not isinstance(arguments, dict)
                or set(arguments) != {"room_type"}
                or type(arguments.get("room_type")) is not str
            ):
                return CallToolResult(
                    content=[
                        TextContent(
                            type="text",
                            text="Invalid tool arguments.",
                        )
                    ],
                    is_error=True,
                )

    return await call_next(ctx)



def create_tenant_mcp(context: TenantContext):
    """Build an MCP server scoped to one authorized tenant."""

    if not isinstance(context, TenantContext):
        raise ValueError("Trusted tenant context required.")

    tenant_id = authorize_tenant(
        context,
        context.tenant_id,
    )

    server = MCPServer(
        name=f"Hotel AI Tools - {tenant_id}",
    )

    server.middleware.append(validate_tool_arguments)

    @server.tool()
    def check_room_availability(room_type: str) -> dict:
        """Check synthetic room availability for this hotel.

        Available room types: standard, deluxe, suite.
        Read-only. No reservation changes.
        """

        return get_tenant_room_availability(
            context=context,
            requested_tenant_id=tenant_id,
            room_type=room_type,
        )

    return server
