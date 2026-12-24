# tests/test_mcp_servers.py

import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def main():
    # Tell the client how to start the server process
    server_params = StdioServerParameters(
        command="python",
        args=["mcp_servers/toy_server/server.py"],
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # Step 1: discover what tools this server offers
            tools = await session.list_tools()
            print("Available tools:", [t.name for t in tools.tools])

            # Step 2: call a tool by name with arguments
            result = await session.call_tool("say_hello", {"name": "Vandana"})
            print("say_hello result:", result.content[0].text)

            result2 = await session.call_tool("add_numbers", {"a": 5, "b": 7})
            print("add_numbers result:", result2.content[0].text)

if __name__ == "__main__":
    asyncio.run(main())