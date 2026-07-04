"""
Meeting summarization module using OpenRouter API.

Calls an LLM to generate concise meeting summaries from transcripts.
Handles long transcripts by chunking and synthesizing.
"""

import json
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from config.settings import settings
from src.analysis.prompt_templates import (
    SYSTEM_PROMPT,
    CHUNK_SUMMARY_PROMPT,
    SYNTHESIS_PROMPT,
)
from src.analysis.chunker import chunk_transcript


# OpenRouter API configuration
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"


def summarize_transcript(transcript: str) -> str:
    """
    Generate a summary of a meeting transcript using an LLM.

    If the transcript is long, it is chunked, each chunk is summarized
    individually, and then a final synthesis produces the unified summary.

    Args:
        transcript: The full meeting transcript text.

    Returns:
        str: A concise meeting summary (3-5 sentences).

    Raises:
        RuntimeError: If the API call fails or returns invalid data.
    """
    chunks = chunk_transcript(transcript)

    if len(chunks) == 1:
        # Short transcript — single-pass summarization
        response = _call_openrouter(SYSTEM_PROMPT, chunks[0])
        parsed = _parse_json_response(response)
        return parsed.get("summary", response)
    else:
        # Long transcript — chunk, summarize each, then synthesize
        chunk_summaries = []
        for i, chunk in enumerate(chunks):
            print(f"Summarizing chunk {i + 1}/{len(chunks)}...")
            response = _call_openrouter(CHUNK_SUMMARY_PROMPT, chunk)
            chunk_summaries.append(response)

        # Synthesize all chunk summaries into a final summary
        combined = "\n\n---\n\n".join(
            f"Segment {i + 1}:\n{s}" for i, s in enumerate(chunk_summaries)
        )
        print("Synthesizing final summary...")
        final_response = _call_openrouter(SYNTHESIS_PROMPT, combined)
        parsed = _parse_json_response(final_response)
        return parsed.get("summary", final_response)


def _call_openrouter(system_prompt: str, user_content: str) -> str:
    """
    Make a chat completion request to the OpenRouter API.

    Args:
        system_prompt: The system message defining LLM behavior.
        user_content: The user message (transcript or chunk text).

    Returns:
        str: The raw text content from the LLM response.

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
            {"role": "system", "content": system_prompt},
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


def _parse_json_response(raw_text: str) -> dict:
    """
    Parse a JSON response from the LLM.

    Handles common issues like markdown fences around JSON.

    Args:
        raw_text: Raw text response from the LLM.

    Returns:
        dict: Parsed JSON object.
    """
    # Strip markdown fences if present
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.split("\n")
        # Remove first and last lines (fences)
        lines = lines[1:-1] if lines[-1].strip() == "```" else lines[1:]
        cleaned = "\n".join(lines)

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        # Return as-is wrapped in a dict if parsing fails
        return {"summary": raw_text}
