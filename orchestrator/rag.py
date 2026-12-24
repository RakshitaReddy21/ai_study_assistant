# orchestrator/rag.py

import os
import json
import sys
import asyncio
from pathlib import Path

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from notion_client import Client
from orchestrator.llm_config import get_llm
from langchain_core.messages import HumanMessage

load_dotenv(dotenv_path=Path(__file__).parent.parent / ".env")

NOTION_TOKEN = os.getenv("NOTION_TOKEN")
NOTION_DATABASE_ID = os.getenv("NOTION_DATABASE_ID", "").replace("-", "")


# ── Notion helpers (direct API calls, no MCP layer needed here) ───────────────

def get_all_notes(topic: str = "", limit: int = 10) -> list[dict]:
    """
    Fetch notes directly from Notion.
    Searches title for topic keyword (case-insensitive).
    """
    if not NOTION_TOKEN or not NOTION_DATABASE_ID:
        return []

    notion = Client(auth=NOTION_TOKEN)
    query_params = {"database_id": NOTION_DATABASE_ID, "page_size": limit}

    # Search by title keyword if topic provided
    if topic:
        query_params["filter"] = {
            "property": "Name",
            "title": {"contains": topic}
        }

    try:
        response = notion.databases.query(**query_params)
        return response.get("results", [])
    except Exception as e:
        print(f"[RAG] Notion query error: {e}")
        return []


def get_page_text(page_id: str) -> str:
    """Fetch full text content of a Notion page."""
    if not NOTION_TOKEN:
        return ""

    notion = Client(auth=NOTION_TOKEN)
    try:
        response = notion.blocks.children.list(block_id=page_id)
        blocks = response.get("results", [])
        parts = []
        for block in blocks:
            block_type = block.get("type", "")
            block_data = block.get(block_type, {})
            rich_text = block_data.get("rich_text", [])
            text = "".join(rt.get("plain_text", "") for rt in rich_text)
            if text:
                if block_type == "heading_2":
                    parts.append(f"\n## {text}")
                elif block_type == "heading_3":
                    parts.append(f"\n### {text}")
                elif block_type == "bulleted_list_item":
                    parts.append(f"  • {text}")
                else:
                    parts.append(text)
        return "\n".join(parts)
    except Exception as e:
        print(f"[RAG] Error reading page {page_id}: {e}")
        return ""


def get_title(page: dict) -> str:
    """Extract title from a Notion page object."""
    props = page.get("properties", {})
    title_prop = props.get("Name") or props.get("title") or {}
    title_arr = title_prop.get("title", [])
    return title_arr[0].get("plain_text", "Untitled") if title_arr else "Untitled"


# ── Context assembly ──────────────────────────────────────────────────────────

def build_context(topic: str = "", max_chars: int = 4000) -> str:
    """
    Retrieve notes and assemble them into a single context string.
    Falls back to all notes if topic-filtered search returns nothing.
    """
    # Try topic filter first
    pages = get_all_notes(topic=topic, limit=10)

    # If no results with filter, get all notes (LLM will focus on topic)

    if not pages:
        return ""

    parts = []
    total = 0

    for page in pages:
        if total >= max_chars:
            break
        title = get_title(page)
        content = get_page_text(page["id"])
        block = f"--- NOTE: {title} ---\n{content}\n"
        remaining = max_chars - total
        if len(block) > remaining:
            block = block[:remaining] + "\n[truncated]"
        parts.append(block)
        total += len(block)

    return "\n".join(parts)


# ── RAG functions ─────────────────────────────────────────────────────────────

async def answer_from_notes(question: str, topic: str = "") -> str:
    """Answer a question using the student's saved Notion notes."""
    print(f"[RAG] Retrieving notes for topic: '{topic or 'all'}'")
    context = build_context(topic=topic)

    if not context:
        return (
            f"❌ No notes found for topic: **'{topic}'**\n\n"
            f"Your saved topics are likely named differently in Notion. Try:\n"
            f"- Leave topic empty to search all notes\n"
            f"- Use the exact title keyword (e.g. 'OOP' not 'oops')\n"
            f"- Save a note first using the Chat Agent"
        )

    print(f"[RAG] Retrieved {len(context)} chars of context")
    llm = get_llm(temperature=0.3)

    prompt = f"""You are an AI Study Assistant helping a student review their notes.

The student has saved the following study notes:

{context}

---

Using the notes above, answer this question:
{question}

Guidelines:
- Ground your answer in the notes — reference specific content
- If the notes don't cover something, say so and suggest they add it
- Be encouraging and pedagogical
- Point out any gaps you notice in the notes
"""
    response = await llm.ainvoke([HumanMessage(content=prompt)])
    return response.content


async def quiz_from_notes(topic: str) -> str:
    """Generate a quiz based on the student's saved notes."""
    print(f"[RAG] Generating quiz for topic: '{topic}'")
    context = build_context(topic=topic)

    if not context:
        return (
            f"❌ No notes found for topic: **'{topic}'**\n\n"
            f"Tips:\n"
            f"- Check your spelling — Notion search is case-sensitive\n"
            f"- Your OOP note is titled 'OOP - Key Concepts', so type **OOP** not oops\n"
            f"- Go to Chat Agent and type: *Get all my notes from Notion* to see exact titles"
        )

    llm = get_llm(temperature=0.5)

    prompt = f"""You are an AI Study Assistant creating a quiz for a student.

The student's notes:

{context}

---

Create 5 quiz questions based on these notes.
Mix: 2 recall, 2 understanding, 1 application question.

Format:
Q1. [Question]
Type: [Recall/Understanding/Application]
Hint: [Small hint]

Then add:
ANSWERS:
A1. [Answer]
...etc
"""
    response = await llm.ainvoke([HumanMessage(content=prompt)])
    return response.content


async def summarize_notes(topic: str) -> str:
    """Generate a structured summary of notes on a topic."""
    print(f"[RAG] Summarizing notes for topic: '{topic}'")
    context = build_context(topic=topic)

    if not context:
        return (
            f"❌ No notes found for topic: **'{topic}'**\n\n"
            f"Try the exact keyword from your note title."
        )

    llm = get_llm(temperature=0.2)

    prompt = f"""You are an AI Study Assistant summarizing a student's notes.

The student's notes:

{context}

---

Create a structured summary:

## 🎯 Key Concepts
## 💡 What You Know Well
## ⚠️ Gaps to Review
## 📋 Quick Reference (3-5 bullet points)
## 🚀 Suggested Next Steps

Be specific — reference actual content from the notes.
"""
    response = await llm.ainvoke([HumanMessage(content=prompt)])
    return response.content