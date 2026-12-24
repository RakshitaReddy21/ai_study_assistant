# tests/test_notion.py

import asyncio
import sys
import json
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())


async def main():
    server_params = StdioServerParameters(
        command="python",
        args=["mcp_servers/notion_server/server.py"],
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # ── 1. list tools ─────────────────────────────────────────────
            tools = await session.list_tools()
            print("Available tools:")
            for t in tools.tools:
                print(f"  • {t.name}")
            print()

            # ── 2. save a note ────────────────────────────────────────────
            print("Saving a note to Notion...\n")
            result = await session.call_tool("save_note_to_notion", {
                "title": "Recursion - Key Concepts",
                "topic": "recursion",
                "content": (
                    "Recursion is when a function calls itself.\n"
                    "- Always define a base case to stop the recursion\n"
                    "- Each call adds a frame to the call stack\n"
                    "- Python has a default recursion limit of 1000\n"
                    "The two key parts: base case and recursive case."
                ),
                "tags": "python,algorithms,recursion,beginner",
                "video_urls": "https://www.youtube.com/watch?v=example1",
            })
            print(result.content[0].text)
            print()

            # ── 3. save a second note ─────────────────────────────────────
            result2 = await session.call_tool("save_note_to_notion", {
                "title": "Dynamic Programming - Intro",
                "topic": "dynamic programming",
                "content": (
                    "DP is an optimization technique for overlapping subproblems.\n"
                    "- Memoization: top-down approach (recursion + cache)\n"
                    "- Tabulation: bottom-up approach (iterative)\n"
                    "Key insight: store results of expensive function calls."
                ),
                "tags": "python,algorithms,dp,intermediate",
            })
            print(result2.content[0].text)
            print()

            # ── 4. get all notes ──────────────────────────────────────────
            print("Fetching all notes...\n")
            all_notes = await session.call_tool("get_notes_from_notion", {})
            raw = all_notes.content[0].text
            print("Raw notes response:", raw[:200])  # debug print
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                print("Could not parse notes as JSON — server returned:", raw)
                return
            print(f"Found {data['total_found']} notes:")
            for note in data["notes"]:
                print(f"  📄 {note['title']}")
                print(f"     Topic : {note['topic']}")
                print(f"     Tags  : {note['tags']}")
                print(f"     URL   : {note['url']}")
            print()

            # ── 5. filter by topic ────────────────────────────────────────
            print("Filtering notes by topic 'recursion'...\n")
            filtered = await session.call_tool("get_notes_from_notion", {
                "topic": "recursion",
            })
            print(filtered.content[0].text)
            print()

            # ── 6. read full content of first note ────────────────────────
            if data["notes"]:
                first_page_id = data["notes"][0]["page_id"]
                print(f"Reading content of: {data['notes'][0]['title']}\n")
                content = await session.call_tool("get_note_content", {
                    "page_id": first_page_id,
                })
                print(content.content[0].text)
                print()

            # ── 7. search notes ───────────────────────────────────────────
            print("Searching for 'recursion'...\n")
            search = await session.call_tool("search_notes", {
                "query": "recursion",
            })
            print(search.content[0].text)


if __name__ == "__main__":
    asyncio.run(main())