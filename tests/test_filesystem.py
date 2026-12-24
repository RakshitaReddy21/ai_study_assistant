# tests/test_filesystem.py

import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    server_params = StdioServerParameters(
        command="python",
        args=["mcp_servers/filesystem_server/server.py"],
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # ── 1. list all available tools ───────────────────────────────
            tools = await session.list_tools()
            print("Available tools:")
            for t in tools.tools:
                print(f"  • {t.name}: {t.description.splitlines()[0]}")
            print()

            # ── 2. save progress for two topics ──────────────────────────
            r = await session.call_tool("save_progress", {
                "topic": "recursion",
                "status": "in_progress",
                "completion_percent": 40,
                "time_spent_minutes": 90,
                "notes_summary": "Base case clear, still shaky on stack frames",
            })
            print("save_progress:", r.content[0].text)

            r = await session.call_tool("save_progress", {
                "topic": "binary_trees",
                "status": "completed",
                "completion_percent": 100,
                "time_spent_minutes": 180,
                "notes_summary": "BFS and DFS fully understood",
            })
            print("save_progress:", r.content[0].text)
            print()


            # ── 3. update time spent ──────────────────────────
            r = await session.call_tool(
                "update_time_spent",
                {
                    "topic": "recursion",
                    "additional_minutes": 30
                }
            )

            print("update_time_spent:", r.content[0].text)
            print()

            # ── 4. fetch summary ──────────────────────────────────────────
            r = await session.call_tool("get_study_summary", {})
            print(r.content[0].text)
            print()

            # ── 4. add reminders ──────────────────────────────────────────
            r = await session.call_tool("add_reminder", {
                "topic": "recursion",
                "date": "2025-07-05",
                "time": "18:00",
                "message": "Practice 5 recursion problems on LeetCode",
            })
            print("add_reminder:", r.content[0].text)

            r = await session.call_tool("add_reminder", {
                "topic": "graphs",
                "date": "2025-07-06",
                "time": "10:00",
                "message": "Watch MIT OpenCourseWare graph algorithms lecture",
            })
            print("add_reminder:", r.content[0].text)
            print()

            # ── 5. get reminders ──────────────────────────────────────────
            r = await session.call_tool("get_reminders", {})
            print("All reminders:", r.content[0].text)
            print()

            # ── 6. test validation (bad status) ──────────────────────────
            r = await session.call_tool("save_progress", {
                "topic": "sorting",
                "status": "maybe_later",   # invalid on purpose
                "completion_percent": 20,
                "time_spent_minutes": 30,
            })
            print("Validation test:", r.content[0].text)

            # ── 7. delete a reminder (grab id from step 4) ───────────────
            reminders = await session.call_tool("get_reminders", {"topic": "recursion"})
            import json
            rems = json.loads(reminders.content[0].text)
            rid = rems[0]["id"]
            r = await session.call_tool("delete_reminder", {"reminder_id": rid})
            print("\ndelete_reminder:", r.content[0].text)


if __name__ == "__main__":
    asyncio.run(main())