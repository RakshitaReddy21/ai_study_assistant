# orchestrator/mcp_client.py

from pathlib import Path
from langchain_mcp_adapters.client import MultiServerMCPClient

# Absolute path to the project root — used to build server script paths.
# Path(__file__) = this file (mcp_client.py)
# .parent.parent   = project root
PROJECT_ROOT = Path(__file__).parent.parent


def get_mcp_client() -> MultiServerMCPClient:
    """
    Build and return a MultiServerMCPClient configured with all
    currently available MCP servers.

    Why MultiServerMCPClient?
    It manages multiple MCP server subprocess connections simultaneously.
    It keeps them alive for the full duration of the agent's execution,
    then cleanly shuts them down. Without it, you'd have to manually
    manage async context managers for each server — messy and error-prone.

    To add a new server later (e.g. Notion), just add an entry here.
    The agent automatically gets the new tools — zero other changes needed.

    Returns:
        A configured MultiServerMCPClient (use as an async context manager).
    """
    return MultiServerMCPClient(
        {
            "filesystem": {
                "command": "python",
                "args": [str(PROJECT_ROOT / "mcp_servers/filesystem_server/server.py")],
                "transport": "stdio",
            },
            "youtube": {
                "command": "python",
                "args": [str(PROJECT_ROOT / "mcp_servers/youtube_server/server.py")],
                "transport": "stdio",
            },
            "notion": {
                "command": "python",
                "args": [str(PROJECT_ROOT / "mcp_servers/notion_server/server.py")],
                "transport": "stdio",
            },
        }
    )