"""
Notion export module.

Creates new pages in a Notion database with meeting summaries
and action items using the Notion API v1.
"""

import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from config.settings import settings


# Notion API configuration
NOTION_API_URL = "https://api.notion.com/v1/pages"
NOTION_API_VERSION = "2022-06-28"


def export_to_notion(
    summary: str,
    action_items: list[dict],
    title: str = "Meeting Summary",
    date: str = None,
) -> str:
    """
    Export meeting summary and action items to a Notion database page.

    Creates a new page in the configured Notion database with the meeting
    title, date, summary, and action items.

    Args:
        summary: The meeting summary text.
        action_items: List of action item dicts.
        title: Title for the Notion page.
        date: Meeting date in ISO format (YYYY-MM-DD).

    Returns:
        str: URL of the created Notion page.

    Raises:
        RuntimeError: If Notion credentials are missing or API call fails.
    """
    if not settings.notion_api_key:
        raise RuntimeError(
            "Notion API key not configured. "
            "Set NOTION_API_KEY in your .env file."
        )

    if not settings.notion_database_id:
        raise RuntimeError(
            "Notion database ID not configured. "
            "Set NOTION_DATABASE_ID in your .env file."
        )

    from datetime import datetime
    if date is None:
        date = datetime.now().strftime("%Y-%m-%d")

    page_title = f"{title} — {date}"

    # Build the page payload
    payload = {
        "parent": {"database_id": settings.notion_database_id},
        "properties": {
            "Name": {
                "title": [{"text": {"content": page_title}}]
            },
            "Date": {
                "date": {"start": date}
            },
        },
        "children": _build_page_content(summary, action_items),
    }

    headers = {
        "Authorization": f"Bearer {settings.notion_api_key}",
        "Content-Type": "application/json",
        "Notion-Version": NOTION_API_VERSION,
    }

    try:
        response = requests.post(NOTION_API_URL, headers=headers, json=payload)
        response.raise_for_status()
    except requests.exceptions.HTTPError as e:
        raise RuntimeError(
            f"Notion API error {response.status_code}: {response.text}"
        ) from e
    except requests.exceptions.ConnectionError:
        raise RuntimeError(
            "Cannot reach Notion API. Check your internet connection."
        )

    data = response.json()
    page_url = data.get("url", "")
    print(f"Notion page created: {page_url}")
    return page_url


def _build_page_content(summary: str, action_items: list[dict]) -> list[dict]:
    """
    Build Notion block children for the page content.

    Args:
        summary: Meeting summary text.
        action_items: List of action item dicts.

    Returns:
        list[dict]: Notion block objects for the page body.
    """
    blocks = []

    # Summary heading
    blocks.append({
        "object": "block",
        "type": "heading_2",
        "heading_2": {
            "rich_text": [{"type": "text", "text": {"content": "Summary"}}]
        },
    })

    # Summary paragraph
    blocks.append({
        "object": "block",
        "type": "paragraph",
        "paragraph": {
            "rich_text": [{"type": "text", "text": {"content": summary}}]
        },
    })

    # Action items heading
    blocks.append({
        "object": "block",
        "type": "heading_2",
        "heading_2": {
            "rich_text": [{"type": "text", "text": {"content": "Action Items"}}]
        },
    })

    # Action items as bulleted list
    for item in action_items:
        task = item.get("task", "—")
        owner = item.get("owner", "unassigned")
        deadline = item.get("deadline", "not specified")
        confidence = item.get("confidence", "low")

        bullet_text = f"{task} — Owner: {owner} — Deadline: {deadline} [{confidence}]"
        blocks.append({
            "object": "block",
            "type": "bulleted_list_item",
            "bulleted_list_item": {
                "rich_text": [{"type": "text", "text": {"content": bullet_text}}]
            },
        })

    return blocks
