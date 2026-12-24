# tests/test_rag.py

import asyncio
import sys
from pathlib import Path

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

sys.path.insert(0, str(Path(__file__).parent.parent))

from orchestrator.rag import answer_from_notes, quiz_from_notes, summarize_notes


async def main():
    print("=" * 55)
    print("TEST 1: Answer a question from notes")
    print("=" * 55)
    answer = await answer_from_notes(
        question="What are the key concepts I should know about recursion?",
        topic="recursion"
    )
    print(answer)

    print("\n" + "=" * 55)
    print("TEST 2: Summarize notes on dynamic programming")
    print("=" * 55)
    summary = await summarize_notes(topic="dynamic programming")
    print(summary)

    print("\n" + "=" * 55)
    print("TEST 3: Quiz from notes")
    print("=" * 55)
    quiz = await quiz_from_notes(topic="recursion")
    print(quiz)

    print("\n" + "=" * 55)
    print("TEST 4: Question with no matching notes")
    print("=" * 55)
    result = await answer_from_notes(
        question="What is a red-black tree?",
        topic="red-black trees"
    )
    print(result)


if __name__ == "__main__":
    asyncio.run(main())