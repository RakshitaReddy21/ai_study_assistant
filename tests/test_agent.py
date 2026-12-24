# tests/test_agent.py

import asyncio
import sys
import asyncio
import sys

# Windows requires this event loop policy for subprocess-based tools (MCP uses subprocesses)
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
from pathlib import Path

# Add project root to path so 'orchestrator' package is importable
sys.path.insert(0, str(Path(__file__).parent.parent))

from orchestrator.agent import run_agent


async def test_case(label: str, query: str):
    """Helper to run and display a single test case."""
    print(f"\n{'='*55}")
    print(f"TEST: {label}")
    print(f"{'='*55}")
    response = await run_agent(query)
    print(f"\nRESPONSE:\n{response}")
    print()


async def main():
    # ── Test 1: YouTube search only ──────────────────────────────────────────
    await test_case(
        label="YouTube search",
        query="Find me 2 beginner tutorials on binary search trees in Python",
    )

    # ── Test 2: Progress only ────────────────────────────────────────────────
    await test_case(
        label="Save progress",
        query=(
            "Save my study progress: I've completed 60% of linked lists, "
            "spent 120 minutes on it, status is in_progress. "
            "My notes: understood singly linked lists, still working on doubly linked."
        ),
    )

    # ── Test 3: Multi-tool (search + save) ───────────────────────────────────
    await test_case(
        label="Multi-tool: search videos + save progress",
        query=(
            "I just started learning dynamic programming. "
            "Find me 2 good tutorial videos and also save my progress "
            "as 10% complete with status in_progress."
        ),
    )

    # ── Test 4: Add a reminder ───────────────────────────────────────────────
    await test_case(
        label="Add reminder",
        query=(
            "Add a study reminder for dynamic programming on 2025-07-10 "
            "at 17:00. Message: Complete first 3 DP problems on LeetCode."
        ),
    )

    # ── Test 5: Full summary ─────────────────────────────────────────────────
    await test_case(
        label="Study summary",
        query="Show me a summary of all my study progress so far.",
    )


if __name__ == "__main__":
    asyncio.run(main())