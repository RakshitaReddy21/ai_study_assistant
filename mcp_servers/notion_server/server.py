# mcp_servers/notion_server/server.py

import os
import json
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
from notion_client import Client
from notion_client.errors import APIResponseError
from mcp.server.fastmcp import FastMCP

# ── setup ─────────────────────────────────────────────────────────────────────
load_dotenv(dotenv_path=Path(__file__).parent.parent.parent / ".env")

NOTION_TOKEN = os.getenv("NOTION_TOKEN")
NOTION_DATABASE_ID = os.getenv("NOTION_DATABASE_ID")

mcp = FastMCP("notion-server")


# ── helpers ───────────────────────────────────────────────────────────────────

def get_notion_client() -> Client:
    """Return an authenticated Notion client, raising clearly if token missing."""
    if not NOTION_TOKEN:
        raise ValueError(
            "NOTION_TOKEN not found. Add it to your .env file."
        )
    return Client(auth=NOTION_TOKEN)


def get_database_id() -> str:
    """Return database ID, raising clearly if missing."""
    if not NOTION_DATABASE_ID:
        raise ValueError(
            "NOTION_DATABASE_ID not found. Add it to your .env file."
        )
    # Notion accepts IDs with or without hyphens — normalize to no hyphens
    return NOTION_DATABASE_ID.replace("-", "")


def make_text_block(text: str) -> dict:
    """Create a Notion paragraph block from plain text."""
    return {
        "object": "block",
        "type": "paragraph",
        "paragraph": {
            "rich_text": [{"type": "text", "text": {"content": text}}]
        }
    }


def make_heading_block(text: str, level: int = 2) -> dict:
    """
    Create a Notion heading block.
    level: 1 = H1 (largest), 2 = H2, 3 = H3 (smallest)
    """
    heading_type = f"heading_{level}"
    return {
        "object": "block",
        "type": heading_type,
        heading_type: {
            "rich_text": [{"type": "text", "text": {"content": text}}]
        }
    }


def make_bullet_block(text: str) -> dict:
    """Create a Notion bulleted list item block."""
    return {
        "object": "block",
        "type": "bulleted_list_item",
        "bulleted_list_item": {
            "rich_text": [{"type": "text", "text": {"content": text}}]
        }
    }


def extract_page_summary(page: dict) -> dict:
    """
    Pull the fields we care about from a raw Notion API page object.
    The raw response is deeply nested — this flattens it for clean tool output.
    """
    props = page.get("properties", {})

    # Title is always in a special "title" type property
    title = ""
    title_prop = props.get("Name") or props.get("title") or {}
    title_arr = title_prop.get("title", [])
    if title_arr:
        title = title_arr[0].get("plain_text", "")

    # Topic — rich_text type
    topic = ""
    topic_arr = props.get("Topic", {}).get("rich_text", [])
    if topic_arr:
        topic = topic_arr[0].get("plain_text", "")

    # Tags — multi_select type
    tags = [t["name"] for t in props.get("Tags", {}).get("multi_select", [])]

    return {
        "page_id": page["id"],
        "title": title,
        "topic": topic,
        "tags": tags,
        "url": page.get("url", ""),
        "created_time": page.get("created_time", "")[:10],
        "last_edited": page.get("last_edited_time", "")[:10],
    }


# ── MCP tools ─────────────────────────────────────────────────────────────────
@mcp.tool()
def save_note_to_notion(
    title: str,
    topic: str,
    content: str,
    tags: str = "",
    video_urls: str = "",
) -> str:
    """
    Create a new study note page in the Notion database.

    Use this to save summaries, key concepts, or anything the student
    wants to remember about a topic they've studied.

    Args:
        title: The page title (e.g. 'Recursion - Key Concepts').
        topic: The subject area (e.g. 'recursion', 'dynamic programming').
        content: The main note content. Can be multi-line.
        tags: Comma-separated tags (e.g. 'python,algorithms,beginner').
        video_urls: Comma-separated YouTube URLs. Leave empty if none.

    Returns:
        Confirmation message with the URL of the created Notion page.
    """
    try:
        notion = get_notion_client()
        db_id = get_database_id()

        # ── Only use Name (title) — works with any Notion database ───────────
        properties = {
            "Name": {
                "title": [{"text": {"content": title}}]
            },
        }

        # ── Put all metadata in the page body instead of columns ──────────────
        blocks = []

        # Topic + Tags header info
        blocks.append(make_heading_block("📋 Info", level=2))
        blocks.append(make_text_block(f"Topic: {topic}"))
        if tags:
            blocks.append(make_text_block(f"Tags: {tags}"))
        blocks.append(make_text_block(
            f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        ))

        # Main content
        blocks.append(make_heading_block("📝 Notes", level=2))
        for line in content.strip().split("\n"):
            line = line.strip()
            if line:
                if line.startswith(("-", "*")):
                    blocks.append(make_bullet_block(line.lstrip("-* ").strip()))
                else:
                    blocks.append(make_text_block(line))

        # Video references
        if video_urls:
            blocks.append(make_heading_block("🎥 Video References", level=2))
            for url in video_urls.split(","):
                url = url.strip()
                if url:
                    blocks.append(make_bullet_block(url))

        # Footer
        blocks.append(make_heading_block("📊 Metadata", level=3))
        blocks.append(make_text_block(
            f"Saved by AI Study Assistant on "
            f"{datetime.now().strftime('%Y-%m-%d %H:%M')}"
        ))

        response = notion.pages.create(
            parent={"database_id": db_id},
            properties=properties,
            children=blocks,
        )

        return (
            f"✅ Note saved to Notion!\n"
            f"   Title : {title}\n"
            f"   Topic : {topic}\n"
            f"   Tags  : {tags or 'none'}\n"
            f"   URL   : {response['url']}"
        )

    except Exception as e:
        return (
            f"Notion API error: {str(e)}\n"
            f"Check that your integration has access to the database."
        )

@mcp.tool()
def get_notes_from_notion(
    topic: str = "",
    tag: str = "",
    limit: int = 10,
) -> str:
    """
    Retrieve study notes from the Notion database.

    Args:
        topic: Filter notes by topic keyword in title. Leave empty for all.
        tag: Ignored in this version (tags are stored in page body).
        limit: Maximum number of notes to return (1-20). Defaults to 10.

    Returns:
        JSON string with a list of note summaries including title and URL.
    """
    try:
        notion = get_notion_client()
        db_id = get_database_id()
        limit = max(1, min(limit, 20))

        # Query with optional title filter
        query_params = {
            "database_id": db_id,
            "page_size": limit,
        }

        # Filter by title if topic provided
        if topic:
            query_params["filter"] = {
                "property": "Name",
                "title": {"contains": topic}
            }

        response = notion.databases.query(**query_params)
        pages = response.get("results", [])

        if not pages:
            msg = "No notes found"
            if topic:
                msg += f" matching '{topic}'"
            return msg + ". Start saving notes with save_note_to_notion."

        summaries = [extract_page_summary(p) for p in pages]
        return json.dumps({
            "total_found": len(summaries),
            "filter": topic or "none",
            "notes": summaries,
        }, indent=2)

    except Exception as e:
        return f"Notion API error: {str(e)}"


@mcp.tool()
def get_note_content(page_id: str) -> str:
    """
    Retrieve the full text content of a specific Notion note page.

    Use this when the student asks to read or review a specific note
    they've previously saved — for example, to answer questions from it.

    Args:
        page_id: The Notion page ID (from get_notes_from_notion results).

    Returns:
        The full text content of the page, block by block.
    """
    try:
        notion = get_notion_client()

        # Fetch all blocks (content) from the page
        response = notion.blocks.children.list(block_id=page_id)
        blocks = response.get("results", [])

        if not blocks:
            return "This note appears to be empty."

        text_parts = []
        for block in blocks:
            block_type = block.get("type", "")
            block_data = block.get(block_type, {})
            rich_text = block_data.get("rich_text", [])
            text = "".join(rt.get("plain_text", "") for rt in rich_text)

            if not text:
                continue

            # Format based on block type for readable output
            if block_type == "heading_1":
                text_parts.append(f"\n# {text}")
            elif block_type == "heading_2":
                text_parts.append(f"\n## {text}")
            elif block_type == "heading_3":
                text_parts.append(f"\n### {text}")
            elif block_type == "bulleted_list_item":
                text_parts.append(f"  • {text}")
            else:
                text_parts.append(text)

        return "\n".join(text_parts)

    except APIResponseError as e:
        return f"Notion API error: {str(e)}"
    except ValueError as e:
        return f"Configuration error: {e}"
    except Exception as e:
        return f"Unexpected error reading note: {e}"


@mcp.tool()
def search_notes(query: str) -> str:
    """
    Search across all Notion notes by keyword in the title.

    Args:
        query: The keyword or phrase to search for in note titles.

    Returns:
        JSON string with matching notes and their URLs.
    """
    try:
        notion = get_notion_client()

        response = notion.search(
            query=query,
            filter={"property": "object", "value": "page"},
            page_size=5,
        )

        results = response.get("results", [])
        if not results:
            return f"No notes found matching '{query}'."

        summaries = [extract_page_summary(p) for p in results]
        return json.dumps({
            "query": query,
            "total_found": len(summaries),
            "notes": summaries,
        }, indent=2)

    except Exception as e:
        return f"Notion API error: {str(e)}"

@mcp.tool()
def answer_question_from_notes(question: str, topic: str = "") -> str:
    """
    Answer a question using the student's own saved Notion notes (RAG).

    Use this when the student asks something like:
    - "What did I learn about recursion?"
    - "Based on my notes, explain dynamic programming"
    - "What do my notes say about base cases?"

    Args:
        question: The question to answer using saved notes.
        topic: Topic to filter notes by (e.g. 'recursion'). Leave empty
               to search across all saved notes.

    Returns:
        An answer grounded in the student's own saved notes.
    """
    import asyncio
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent.parent.parent))

    from orchestrator.rag import answer_from_notes
    try:
        return asyncio.run(answer_from_notes(question=question, topic=topic))
    except Exception as e:
        return f"RAG error: {str(e)}"


@mcp.tool()
def quiz_me_on_topic(topic: str) -> str:
    """
    Generate a quiz based on the student's own saved notes on a topic.

    Use this when the student asks to be tested or quizzed on something
    they've been studying, e.g. "Quiz me on recursion".

    Args:
        topic: The topic to generate quiz questions for.
                Must match a topic the student has saved notes on.

    Returns:
        5 quiz questions with hints and answers, based on the student's notes.
    """
    import asyncio
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent.parent.parent))

    from orchestrator.rag import quiz_from_notes
    try:
        return asyncio.run(quiz_from_notes(topic=topic))
    except Exception as e:
        return f"Quiz generation error: {str(e)}"
    
    
if __name__ == "__main__":
    mcp.run(transport="stdio")