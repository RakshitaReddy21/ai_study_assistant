# orchestrator/agent.py

import asyncio
import asyncio
import sys
import warnings
from pathlib import Path

# Ensure project root is on the path when running this file directly
sys.path.insert(0, str(Path(__file__).parent.parent))

# Windows requires this event loop policy for subprocess-based tools (MCP uses subprocesses)
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

warnings.filterwarnings("ignore", category=DeprecationWarning)
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.prebuilt import create_react_agent

from orchestrator.llm_config import get_llm
from orchestrator.mcp_client import get_mcp_client

# ── system prompt ─────────────────────────────────────────────────────────────
# This is what shapes the agent's personality and behavior.
# A good system prompt is the difference between a generic chatbot and a
# focused, useful assistant. Notice how we tell it:
#   1. What role it plays
#   2. What tools it has and when to use them
#   3. How to format responses
SYSTEM_PROMPT = """You are an intelligent AI Study Assistant helping students
learn effectively. You have access to the following tools:

YOUTUBE TOOLS:
- search_youtube_tutorials: Search for tutorial videos on any study topic
- get_video_details: Get full details (duration, views) for a specific video
- search_playlists: Find full course playlists on a topic

FILESYSTEM TOOLS:
- save_progress: Save or update study progress for a topic
- get_progress: Retrieve progress for a specific topic or all topics
- get_study_summary: Get a formatted overview of all study progress
- add_reminder: Create a study reminder with date and time
- get_reminders: View upcoming study reminders
- delete_reminder: Remove a reminder by its id

NOTION TOOLS:
- save_note_to_notion: Save a study note/summary to Notion database
- get_notes_from_notion: Retrieve notes filtered by topic or tag
- get_note_content: Read full content of a specific note
- search_notes: Search notes by keyword in title
- answer_question_from_notes: Answer questions using saved notes (RAG)
- quiz_me_on_topic: Generate a quiz from saved notes on a topic

BEHAVIOR GUIDELINES:
- Always use tools to find real information; never make up video URLs or titles
- When a user asks to find videos AND save progress, do BOTH in the same response
- When showing videos, always include the URL so the user can click through
- For progress updates, confirm what was saved back to the user
- Be encouraging and motivating — the user is a student trying to learn
- If a tool returns an error, explain it clearly and suggest a fix

Keep responses concise and well-structured."""


async def run_agent(user_message: str) -> str:
    """
    Run the study assistant agent for a single user message.

    This is the main entry point your frontend (and test scripts) will call.

    How it works:
    1. Opens connections to all MCP servers (filesystem + youtube)
    2. Loads all their tools as LangChain-compatible tools
    3. Creates a LangGraph ReAct agent with those tools + Gemini
    4. Invokes the agent with the user's message
    5. The agent loops: think → call tool → observe → think → respond
    6. Returns the final text response
    7. MCP server connections are cleanly closed on exit

    Args:
        user_message: The user's input string.

    Returns:
        The agent's final text response.
    """
    llm = get_llm()

    
    # Get all tools from all connected MCP servers
    # calls list_tools() on each server and wraps results
    # as LangChain BaseTool instances
    client = get_mcp_client()
    tools = await client.get_tools()

    print(f"\n[Agent] Loaded {len(tools)} tools: {[t.name for t in tools]}")
    print(f"[Agent] User: {user_message}\n")

    # create_react_agent builds a LangGraph StateGraph with:
    #   - an "agent" node (LLM decides next action)
    #   - a "tools" node (executes the chosen tool)
    #   - edges that loop between them until the LLM stops calling tools
    agent = create_react_agent(
        model=llm,
        tools=tools,
        prompt=SYSTEM_PROMPT,  # injects system prompt into state
    )

        # The agent expects messages in LangChain message format
    result = await agent.ainvoke({
        "messages": [HumanMessage(content=user_message)]
    })

    # result["messages"] is the full conversation history including
    # tool calls and tool results. The LAST message is the final answer.
    final_message = result["messages"][-1]
    return final_message.content


async def run_interactive_session():
    """
    Simple interactive loop for testing the agent in the terminal.
    Type 'quit' or 'exit' to stop.
    """
    print("=" * 55)
    print("   AI Study Assistant — Interactive Terminal Mode")
    print("   Type 'quit' to exit")
    print("=" * 55)

    while True:
        try:
            user_input = input("\nYou: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nGoodbye!")
            break

        if not user_input:
            continue

        if user_input.lower() in {"quit", "exit", "bye"}:
            print("Goodbye! Keep studying 📚")
            break

        try:
            response = await run_agent(user_input)
            print(f"\nAssistant:\n{response}")
        except Exception as e:
            print(f"\n[Error] {e}")
            print("Try rephrasing or check your API keys.")


if __name__ == "__main__":
    asyncio.run(run_interactive_session())