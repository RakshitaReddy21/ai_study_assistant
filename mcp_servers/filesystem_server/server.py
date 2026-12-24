# mcp_servers/filesystem_server/server.py

import json
import uuid
from datetime import datetime
from pathlib import Path
from mcp.server.fastmcp import FastMCP

# ── constants ────────────────────────────────────────────────────────────────
# Path() gives us cross-platform file paths (works on Windows, Mac, Linux)
# .parent.parent.parent goes: filesystem_server/ → mcp_servers/ → project root
BASE_DIR = Path(__file__).parent.parent.parent / "data"
PROGRESS_FILE = BASE_DIR / "progress.json"
REMINDERS_FILE = BASE_DIR / "reminders.json"

mcp = FastMCP("filesystem-server")


# ── helpers (not MCP tools — internal use only) ───────────────────────────────

def ensure_data_dir():
    """Create the data/ directory and empty JSON files if they don't exist yet."""
    BASE_DIR.mkdir(exist_ok=True)
    if not PROGRESS_FILE.exists():
        PROGRESS_FILE.write_text("{}")
    if not REMINDERS_FILE.exists():
        REMINDERS_FILE.write_text("[]")


def load_json(path: Path) -> dict | list:
    """Load and return parsed JSON from a file."""
    return json.loads(path.read_text())


def save_json(path: Path, data: dict | list):
    """Serialize data to JSON and write it to a file (pretty-printed)."""
    path.write_text(json.dumps(data, indent=2))


# ── progress tools ────────────────────────────────────────────────────────────

@mcp.tool()
def save_progress(
    topic: str,
    status: str,
    completion_percent: int,
    time_spent_minutes: int,
    notes_summary: str = "",
) -> str:
    """
    Save or update study progress for a topic.

    Args:
        topic: The subject being studied (e.g. 'recursion', 'binary trees').
        status: One of 'not_started', 'in_progress', or 'completed'.
        completion_percent: Integer from 0 to 100.
        time_spent_minutes: Total minutes spent studying this topic so far.
        notes_summary: Optional short summary of what was learned.

    Returns:
        Confirmation message with the saved data.
    """
    ensure_data_dir()

    # Validate status early — better to fail here than silently store bad data
    valid_statuses = {"not_started", "in_progress", "completed"}
    if status not in valid_statuses:
        return f"Error: status must be one of {valid_statuses}, got '{status}'"

    if not (0 <= completion_percent <= 100):
        return "Error: completion_percent must be between 0 and 100"

    progress = load_json(PROGRESS_FILE)
    progress[topic] = {
        "status": status,
        "completion_percent": completion_percent,
        "time_spent_minutes": time_spent_minutes,
        "last_studied": datetime.now().strftime("%Y-%m-%d"),
        "notes_summary": notes_summary,
    }
    save_json(PROGRESS_FILE, progress)
    return f"Progress saved for '{topic}': {completion_percent}% complete ({status})"


@mcp.tool()
def get_progress(topic: str = "") -> str:
    """
    Retrieve study progress. Returns all topics if no topic is specified.

    Args:
        topic: Specific topic to look up. Leave empty to get all topics.

    Returns:
        JSON string of the progress data.
    """
    ensure_data_dir()
    progress = load_json(PROGRESS_FILE)

    if topic:
        if topic not in progress:
            return f"No progress found for topic '{topic}'"
        return json.dumps({topic: progress[topic]}, indent=2)

    if not progress:
        return "No progress recorded yet."

    return json.dumps(progress, indent=2)


@mcp.tool()
def update_time_spent(
    topic: str,
    additional_minutes: int
) -> str:
    """Add additional study time to an existing topic."""

    ensure_data_dir()

    progress = load_json(PROGRESS_FILE)

    if topic not in progress:
        return (
            f"Error: topic '{topic}' does not exist. "
            "Create it first using save_progress()."
        )

    progress[topic]["time_spent_minutes"] += additional_minutes

    save_json(PROGRESS_FILE, progress)

    total = progress[topic]["time_spent_minutes"]

    return (
        f"Added {additional_minutes} minutes to '{topic}'. "
        f"Total time spent is now {total} minutes."
    )


@mcp.tool()
def get_study_summary() -> str:
    """
    Returns a human-readable summary of all study progress.

    Returns:
        A formatted text summary showing all topics and their completion status.
    """
    ensure_data_dir()
    progress = load_json(PROGRESS_FILE)

    if not progress:
        return "No study progress found. Start by saving progress for a topic!"

    lines = ["📚 Study Progress Summary", "=" * 35]
    for topic, data in progress.items():
        bar_filled = int(data["completion_percent"] / 10)
        bar = "█" * bar_filled + "░" * (10 - bar_filled)
        lines.append(
            f"\n🔹 {topic.title()}\n"
            f"   [{bar}] {data['completion_percent']}%\n"
            f"   Status       : {data['status']}\n"
            f"   Time spent   : {data['time_spent_minutes']} mins\n"
            f"   Last studied : {data['last_studied']}\n"
            f"   Notes        : {data['notes_summary'] or 'None'}"
        )
    return "\n".join(lines)


# ── reminder tools ────────────────────────────────────────────────────────────

@mcp.tool()
def add_reminder(
    topic: str,
    date: str,
    time: str,
    message: str,
) -> str:
    """
    Create a new study reminder.

    Args:
        topic: The subject this reminder is for.
        date: Date in YYYY-MM-DD format (e.g. '2025-07-05').
        time: Time in HH:MM 24-hour format (e.g. '18:00').
        message: What to study or do at that time.

    Returns:
        Confirmation with the reminder id.
    """
    ensure_data_dir()

    # Validate date and time formats upfront
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        return "Error: date must be in YYYY-MM-DD format (e.g. '2025-07-05')"

    try:
        datetime.strptime(time, "%H:%M")
    except ValueError:
        return "Error: time must be in HH:MM 24-hour format (e.g. '18:00')"

    reminders = load_json(REMINDERS_FILE)
    reminder = {
        "id": f"r{str(uuid.uuid4())[:8]}",   # short unique id
        "topic": topic,
        "date": date,
        "time": time,
        "message": message,
    }
    reminders.append(reminder)
    save_json(REMINDERS_FILE, reminders)
    return f"Reminder created (id: {reminder['id']}) — {topic} on {date} at {time}"


@mcp.tool()
def get_reminders(topic: str = "") -> str:
    """
    Retrieve all reminders, or filter by topic.

    Args:
        topic: Filter to reminders for this topic only. Leave empty for all.

    Returns:
        JSON string of matching reminders.
    """
    ensure_data_dir()
    reminders = load_json(REMINDERS_FILE)

    if topic:
        reminders = [r for r in reminders if r["topic"] == topic]

    if not reminders:
        return f"No reminders found{f' for topic {topic!r}' if topic else ''}."

    return json.dumps(reminders, indent=2)


@mcp.tool()
def delete_reminder(reminder_id: str) -> str:
    """
    Delete a reminder by its id.

    Args:
        reminder_id: The id returned when the reminder was created (e.g. 'r3a2f1b0').

    Returns:
        Confirmation or error message.
    """
    ensure_data_dir()
    reminders = load_json(REMINDERS_FILE)
    original_count = len(reminders)
    reminders = [r for r in reminders if r["id"] != reminder_id]

    if len(reminders) == original_count:
        return f"No reminder found with id '{reminder_id}'"

    save_json(REMINDERS_FILE, reminders)
    return f"Reminder '{reminder_id}' deleted successfully."


if __name__ == "__main__":
    mcp.run(transport="stdio")