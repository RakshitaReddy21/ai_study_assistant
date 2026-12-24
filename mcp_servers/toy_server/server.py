# mcp_servers/toy_server/server.py

from mcp.server.fastmcp import FastMCP

# This creates an MCP server instance named "toy-server".
# The name is what a client sees when it connects.
mcp = FastMCP("toy-server")


@mcp.tool()
def say_hello(name: str) -> str:
    """Greets the given person by name."""
    return f"Hello, {name}! Your MCP server is alive."


@mcp.tool()
def add_numbers(a: int, b: int) -> int:
    """Adds two integers together."""
    return a + b


if __name__ == "__main__":
    # This starts the server and makes it listen for MCP client connections
    # over stdio (standard input/output) — the simplest MCP transport.
    mcp.run(transport="stdio")