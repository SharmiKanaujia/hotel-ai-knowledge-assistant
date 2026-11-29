
import asyncio
import json
import sys
from pathlib import Path

from mcp import Client, StdioServerParameters


PROJECT_ROOT = Path(__file__).resolve().parents[1]


async def main():
    server = StdioServerParameters(
        command=sys.executable,
        args=["-m", "mcp_server.server"],
        cwd=str(PROJECT_ROOT),
    )

    async with Client(server) as client:
        tools = await client.list_tools()

        print("AVAILABLE TOOLS:")
        for tool in tools.tools:
            print("-", tool.name)

        result = await client.call_tool(
            "check_room_availability",
            {"room_type": "deluxe"},
        )

        if result.is_error:
            raise RuntimeError(result.content)

        print("\nTOOL RESPONSE:")

        if result.structured_content is not None:
            print(json.dumps(result.structured_content, indent=2))
        else:
            for item in result.content:
                if item.type == "text":
                    print(item.text)


if __name__ == "__main__":
    asyncio.run(main())
