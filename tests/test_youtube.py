# tests/test_youtube.py

import asyncio
import json
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    server_params = StdioServerParameters(
        command="python",
        args=["mcp_servers/youtube_server/server.py"],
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

            # ── 2. search for tutorials ───────────────────────────────────
            print("Searching for 'recursion tutorial python beginner'...\n")
            result = await session.call_tool("search_youtube_tutorials", {
                "query": "recursion tutorial python beginner",
                "max_results": 3,
                "order": "relevance",
            })
            data = json.loads(result.content[0].text)
            print(f"Found {data['total_found']} videos:\n")
            for v in data["results"]:
                print(f"  📺 {v['title']}")
                print(f"     Channel : {v['channel']}")
                print(f"     URL     : {v['url']}")
                print(f"     Date    : {v['published_at']}")
                print()

            # ── 3. get details for first result ───────────────────────────
            if data["results"]:
                first_id = data["results"][0]["video_id"]
                print(f"Fetching details for video id: {first_id}\n")
                detail = await session.call_tool("get_video_details", {
                    "video_id": first_id,
                })
                details = json.loads(detail.content[0].text)
                print(f"  Title    : {details['title']}")
                print(f"  Duration : {details.get('duration', 'N/A')}")
                print(f"  Views    : {details.get('view_count', 'N/A'):,}")
                print(f"  Likes    : {details.get('like_count', 'N/A'):,}")
                print()

            # ── 4. search playlists ───────────────────────────────────────
            print("Searching for 'data structures full course' playlists...\n")
            pl_result = await session.call_tool("search_playlists", {
                "query": "data structures full course python",
                "max_results": 2,
            })
            pl_data = json.loads(pl_result.content[0].text)
            for pl in pl_data["results"]:
                print(f"  📋 {pl['title']}")
                print(f"     Channel : {pl['channel']}")
                print(f"     URL     : {pl['url']}")
                print()


             # ── 5. get trending topics ───────────────────────────────────────
            print("\nTrending Educational Videos\n")

            result = await session.call_tool(
                "get_trending_topics",
                {
                    "category": "education"
                }
            )

            print(result.content[0].text)

            # ── 6. test bad input ─────────────────────────────────────────
            bad = await session.call_tool("search_youtube_tutorials", {
                "query": "binary search",
                "max_results": 5,
                "order": "invalid_order",
            })
            print("Bad order test:", bad.content[0].text)


if __name__ == "__main__":
    asyncio.run(main())