# mcp_servers/youtube_server/server.py

import os
import json
from pathlib import Path
from dotenv import load_dotenv
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from mcp.server.fastmcp import FastMCP

# ── environment setup ─────────────────────────────────────────────────────────
# Walk up from this file to the project root and load .env from there.
# Using an explicit path (rather than just load_dotenv()) ensures the server
# finds .env correctly regardless of which directory it's launched from.
env_path = Path(__file__).parent.parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY")

mcp = FastMCP("youtube-server")


# ── helpers ───────────────────────────────────────────────────────────────────

def get_youtube_client():
    """
    Build and return an authenticated YouTube API client.
    Raises a clear error if the API key is missing so the developer
    knows exactly what went wrong instead of getting a cryptic 403.
    """
    if not YOUTUBE_API_KEY:
        raise ValueError(
            "YOUTUBE_API_KEY not found. "
            "Make sure it is set in your .env file at the project root."
        )
    return build("youtube", "v3", developerKey=YOUTUBE_API_KEY)


def format_duration(iso_duration: str) -> str:
    """
    Convert ISO 8601 duration (e.g. 'PT14M33S') to human-readable '14m 33s'.
    YouTube returns durations in this format from the videos.list endpoint.
    """
    import re
    pattern = r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?"
    match = re.match(pattern, iso_duration)
    if not match:
        return "unknown"
    hours, minutes, seconds = (int(x) if x else 0 for x in match.groups())
    parts = []
    if hours:
        parts.append(f"{hours}h")
    if minutes:
        parts.append(f"{minutes}m")
    if seconds:
        parts.append(f"{seconds}s")
    return " ".join(parts) if parts else "0s"


def extract_video_data(item: dict, include_details: bool = False) -> dict:
    """
    Pull only the fields we care about from a raw YouTube API response item.
    This keeps our tool outputs lean and LLM-friendly — the agent doesn't
    need 40 fields when it only uses 6.
    """
    snippet = item.get("snippet", {})

    video_id = (
        item.get("id", {}).get("videoId")          # from search results
        if isinstance(item.get("id"), dict)
        else item.get("id")                         # from videos.list
    )

    data = {
        "video_id": video_id,
        "title": snippet.get("title", "No title"),
        "channel": snippet.get("channelTitle", "Unknown"),
        "published_at": snippet.get("publishedAt", "")[:10],  # just the date
        "description": snippet.get("description", "")[:300],  # trim long descriptions
        "url": f"https://www.youtube.com/watch?v={video_id}",
        "thumbnail": (
            snippet.get("thumbnails", {})
            .get("medium", {})
            .get("url", "")
        ),
    }

    if include_details:
        stats = item.get("statistics", {})
        content = item.get("contentDetails", {})
        data.update({
            "view_count": int(stats.get("viewCount", 0)),
            "like_count": int(stats.get("likeCount", 0)),
            "duration": format_duration(content.get("duration", "PT0S")),
            "comment_count": int(stats.get("commentCount", 0)),
        })

    return data


# ── MCP tools ─────────────────────────────────────────────────────────────────

@mcp.tool()
def search_youtube_tutorials(
    query: str,
    max_results: int = 5,
    order: str = "relevance",
) -> str:
    """
    Search YouTube for tutorial videos on a study topic.

    Args:
        query: The search query, e.g. 'recursion tutorial for beginners'.
        max_results: Number of results to return (1–10). Defaults to 5.
        order: Sort order — 'relevance' (default), 'viewCount', or 'date'.

    Returns:
        JSON string containing a list of matching videos with title,
        channel, URL, published date, and a short description snippet.
    """
    # Guard rails — keep max_results sane to protect API quota
    max_results = max(1, min(max_results, 10))

    valid_orders = {"relevance", "viewCount", "date", "rating"}
    if order not in valid_orders:
        return f"Error: order must be one of {valid_orders}"

    try:
        youtube = get_youtube_client()

        response = youtube.search().list(
            q=query,
            part="snippet",
            type="video",               # videos only, not channels/playlists
            maxResults=max_results,
            order=order,
            relevanceLanguage="en",     # prefer English results
            videoCaption="any",
        ).execute()

        items = response.get("items", [])
        if not items:
            return json.dumps({
                "query": query,
                "results": [],
                "message": "No videos found for this query.",
            })

        videos = [extract_video_data(item) for item in items]

        return json.dumps({
            "query": query,
            "total_found": len(videos),
            "results": videos,
        }, indent=2)

    except HttpError as e:
        error_content = json.loads(e.content.decode())
        error_msg = error_content.get("error", {}).get("message", str(e))
        return f"YouTube API error: {error_msg}"
    except ValueError as e:
        return f"Configuration error: {e}"
    except Exception as e:
        return f"Unexpected error during YouTube search: {e}"


@mcp.tool()
def get_video_details(video_id: str) -> str:
    """
    Fetch detailed information about a specific YouTube video.

    Use this after search_youtube_tutorials to get full stats (views,
    likes, duration) for a video the user wants to study.

    Args:
        video_id: The YouTube video ID (the part after ?v= in the URL).
                  Example: for https://youtube.com/watch?v=dQw4w9WgXcQ
                  the video_id is 'dQw4w9WgXcQ'.

    Returns:
        JSON string with full video details including duration, view count,
        like count, and comment count.
    """
    if not video_id or not video_id.strip():
        return "Error: video_id cannot be empty"

    try:
        youtube = get_youtube_client()

        response = youtube.videos().list(
            part="snippet,statistics,contentDetails",
            id=video_id.strip(),
        ).execute()

        items = response.get("items", [])
        if not items:
            return f"No video found with id '{video_id}'. Check the id and try again."

        video = extract_video_data(items[0], include_details=True)
        return json.dumps(video, indent=2)

    except HttpError as e:
        error_content = json.loads(e.content.decode())
        error_msg = error_content.get("error", {}).get("message", str(e))
        return f"YouTube API error: {error_msg}"
    except ValueError as e:
        return f"Configuration error: {e}"
    except Exception as e:
        return f"Unexpected error fetching video details: {e}"


@mcp.tool()
def search_playlists(query: str, max_results: int = 3) -> str:
    """
    Search YouTube for educational playlists on a topic.

    Playlists are often better than individual videos for structured
    learning — this tool helps find full course-style content.

    Args:
        query: Topic to search for, e.g. 'data structures full course'.
        max_results: Number of playlists to return (1–5). Defaults to 3.

    Returns:
        JSON string with playlist titles, channel names, and URLs.
    """
    max_results = max(1, min(max_results, 5))

    try:
        youtube = get_youtube_client()

        response = youtube.search().list(
            q=query,
            part="snippet",
            type="playlist",
            maxResults=max_results,
            relevanceLanguage="en",
        ).execute()

        items = response.get("items", [])
        if not items:
            return json.dumps({"query": query, "results": [], "message": "No playlists found."})

        playlists = []
        for item in items:
            snippet = item["snippet"]
            playlist_id = item["id"]["playlistId"]
            playlists.append({
                "playlist_id": playlist_id,
                "title": snippet.get("title", ""),
                "channel": snippet.get("channelTitle", ""),
                "description": snippet.get("description", "")[:200],
                "url": f"https://www.youtube.com/playlist?list={playlist_id}",
                "thumbnail": snippet.get("thumbnails", {}).get("medium", {}).get("url", ""),
            })

        return json.dumps({
            "query": query,
            "total_found": len(playlists),
            "results": playlists,
        }, indent=2)

    except HttpError as e:
        error_content = json.loads(e.content.decode())
        error_msg = error_content.get("error", {}).get("message", str(e))
        return f"YouTube API error: {error_msg}"
    except ValueError as e:
        return f"Configuration error: {e}"
    except Exception as e:
        return f"Unexpected error searching playlists: {e}"


@mcp.tool()
def get_trending_topics(category: str = "education") -> str:
    """
    Get trending videos for a given category.

    Supported categories:
    - education
    - technology
    - gaming
    - music
    """

    category_map = {
        "education": "27",
        "technology": "28",
        "gaming": "20",
        "music": "10",
    }

    if category.lower() not in category_map:
        return (
            f"Unsupported category '{category}'. "
            f"Supported categories are: "
            f"{', '.join(category_map.keys())}"
        )

    category_id = category_map[category.lower()]
    youtube = get_youtube_client()
    request = youtube.videos().list(
    part="snippet",
    chart="mostPopular",
    maxResults=5,
    regionCode="IN"
)

    response = request.execute()

    results = []

    for item in response["items"]:
        title = item["snippet"]["title"]
        channel = item["snippet"]["channelTitle"]
        video_id = item["id"]

        results.append(
            {
                "title": title,
                "channel": channel,
                "url": f"https://www.youtube.com/watch?v={video_id}"
            }
        )

    return json.dumps(results, indent=2)



if __name__ == "__main__":
    mcp.run(transport="stdio")