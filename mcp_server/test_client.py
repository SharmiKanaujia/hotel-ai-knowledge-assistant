
import asyncio
import json

from mcp import Client
from mcp_server.server import mcp


async def main():
    async with Client(mcp) as client:

        # Discover the tools exposed by our server.
        tools = await client.list_tools()

        print("AVAILABLE TOOLS:")
        for tool in tools.tools:
            print("-", tool.name)

        # Call our hotel information tool.
        result = await client.call_tool(
            "get_hotel_info",
            {"topic": "parking"}
        )

        if result.is_error:
            raise RuntimeError(f"MCP tool failed: {result.content}")

        print("\nTOOL RESPONSE:")

        if result.structured_content is not None:
            print(json.dumps(result.structured_content, indent=2))
        else:
            for item in result.content:
                if item.type == "text":
                    print(item.text)


if __name__ == "__main__":
    asyncio.run(main())
