"""
Data models for the meeting summarizer application.

Defines dataclasses for Meeting, ActionItem, and RunResult used
across storage, analysis, and pipeline modules.
"""

from dataclasses import dataclass


@dataclass
class ActionItem:
    """Represents a single action item extracted from a meeting."""

    task: str
    owner: str
    deadline: str
    confidence: str  # "high", "medium", or "low"


@dataclass
class Meeting:
    """Represents a meeting record stored in the database."""

    title: str
    date: str                  # ISO format: "YYYY-MM-DD"
    transcript: str            # full cleaned transcript text
    summary: str               # generated summary string
    action_items: str          # JSON-serialized list of ActionItem dicts
    id: int = None             # set by SQLite on insert
    audio_path: str = None     # path to original audio file, None if text input
    created_at: str = None     # ISO datetime string, set on insert


@dataclass
class RunResult:
    """Represents the result of a full pipeline run."""

    summary: str
    action_items: list[ActionItem]
    transcript: str
    meeting_id: int
    exports: dict[str, str]    # e.g. {"markdown": "data/outputs/...", "calendar": "..."}
