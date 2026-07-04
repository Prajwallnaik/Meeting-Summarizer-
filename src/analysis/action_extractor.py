"""
Action item extraction module using OpenRouter API.

Calls an LLM to extract structured action items from meeting transcripts.
Includes retry logic for JSON parsing failures.
"""

import json
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from config.settings import settings
from src.analysis.prompt_templates import SYSTEM_PROMPT
from src.analysis.chunker import chunk_transcript


# OpenRouter API configuration
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"


def extract_action_items(transcript: str) -> list[dict]:
    """
    Extract action items from a meeting transcript using an LLM.

    Each action item contains: task, owner, deadline, and confidence level.
    Validates JSON response and retries once on parsing failure.

    Args:
        transcript: The full meeting transcript text.

    Returns:
        list[dict]: List of action item dicts with keys:
            - task (str): Description of what needs to be done
            - owner (str): Person responsible, or "unassigned"
            - deadline (str): Due date/time, or "not specified"
            - confidence (str): "high", "medium", or "low"

    Raises:
        RuntimeError: If the API call fails or JSON parsing fails after retry.
    """
    chunks = chunk_transcript(transcript)

    if len(chunks) == 1:
        return _extract_from_text(chunks[0])
    else:
        # Extract from each chunk and combine
        all_items = []
        for i, chunk in enumerate(chunks):
            print(f"Extracting action items from chunk {i + 1}/{len(chunks)}...")
            items = _extract_from_text(chunk)
            all_items.extend(items)

        # Deduplicate by task similarity
        return _deduplicate_items(all_items)


def _extract_from_text(text: str) -> list[dict]:
    """
    Extract action items from a single text segment.

    Makes an API call and parses the JSON response. Retries once if
    JSON parsing fails.

    Args:
        text: Transcript text to extract action items from.

    Returns:
        list[dict]: Extracted action items.

    Raises:
        RuntimeError: If JSON parsing fails after 2 attempts.
    """
    raw_text = _call_openrouter(text)

    # First attempt to parse
    try:
        result = _parse_json(raw_text)
        return result.get("action_items", [])
    except json.JSONDecodeError:
        pass

    # Retry once with the same payload
    print("JSON parsing failed, retrying...")
    raw_text = _call_openrouter(text)

    try:
        result = _parse_json(raw_text)
        return result.get("action_items", [])
    except json.JSONDecodeError:
        raise RuntimeError(
            f"LLM returned invalid JSON after 2 attempts. "
            f"Raw response: {raw_text[:300]}"
        )


def _call_openrouter(user_content: str) -> str:
    """
    Make a chat completion request to OpenRouter for action extraction.

    Args:
        user_content: The transcript text to analyze.

    Returns:
        str: Raw text content from the LLM response.

    Raises:
        RuntimeError: If the API request fails.
    """
    headers = {
        "Authorization": f"Bearer {settings.openrouter_api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "http://localhost:8501",
        "X-Title": "MeetingSummarizer",
    }

    payload = {
        "model": settings.llm_model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ],
        "temperature": 0.2,
        "max_tokens": 2048,
    }

    try:
        response = requests.post(OPENROUTER_URL, headers=headers, json=payload)
        response.raise_for_status()
    except requests.exceptions.HTTPError as e:
        raise RuntimeError(
            f"OpenRouter API error {response.status_code}: {response.text}"
        ) from e
    except requests.exceptions.ConnectionError:
        raise RuntimeError(
            "Cannot reach OpenRouter API. Check your internet connection."
        )

    data = response.json()
    return data["choices"][0]["message"]["content"]


def _parse_json(raw_text: str) -> dict:
    """
    Parse JSON from LLM response, handling markdown fences.

    Args:
        raw_text: Raw text that should contain JSON.

    Returns:
        dict: Parsed JSON object.

    Raises:
        json.JSONDecodeError: If the text is not valid JSON.
    """
    cleaned = raw_text.strip()

    # Strip markdown code fences if present
    if cleaned.startswith("```"):
        lines = cleaned.split("\n")
        lines = lines[1:-1] if lines[-1].strip() == "```" else lines[1:]
        cleaned = "\n".join(lines)

    return json.loads(cleaned)


def _deduplicate_items(items: list[dict]) -> list[dict]:
    """
    Remove duplicate action items, keeping the most detailed version.

    Args:
        items: List of action item dicts.

    Returns:
        list[dict]: Deduplicated list of action items.
    """
    seen_tasks = {}
    for item in items:
        task_key = item.get("task", "").lower().strip()
        if task_key not in seen_tasks:
            seen_tasks[task_key] = item
        else:
            # Keep the one with more detail (longer task description)
            existing = seen_tasks[task_key]
            if len(item.get("task", "")) > len(existing.get("task", "")):
                seen_tasks[task_key] = item

    return list(seen_tasks.values())
