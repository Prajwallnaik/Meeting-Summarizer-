"""
Meeting repository for CRUD operations on the meetings table.

Provides functions to save, retrieve, and list meetings from SQLite.
"""

import json
from datetime import datetime

from src.storage.database import get_connection
from src.storage.models import Meeting


def save_meeting(meeting: Meeting) -> int:
    """
    Insert a meeting record into the database.

    Args:
        meeting: Meeting dataclass instance to persist.

    Returns:
        int: The row ID of the newly inserted meeting.
    """
    conn = get_connection()
    try:
        cursor = conn.execute(
            """
            INSERT INTO meetings (title, date, audio_path, transcript, summary, action_items, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                meeting.title,
                meeting.date,
                meeting.audio_path,
                meeting.transcript,
                meeting.summary,
                meeting.action_items,
                meeting.created_at or datetime.now().isoformat(),
            ),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_meeting(meeting_id: int) -> Meeting:
    """
    Fetch a single meeting by its ID.

    Args:
        meeting_id: The integer primary key of the meeting.

    Returns:
        Meeting: The matching Meeting dataclass instance.

    Raises:
        ValueError: If no meeting is found with the given ID.
    """
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM meetings WHERE id = ?", (meeting_id,)
        ).fetchone()
        if row is None:
            raise ValueError(f"No meeting found with id: {meeting_id}")
        return _row_to_meeting(row)
    finally:
        conn.close()


def get_all_meetings() -> list[Meeting]:
    """
    Fetch all meetings ordered by date descending.

    Returns:
        list[Meeting]: All meeting records, newest first.
    """
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM meetings ORDER BY date DESC"
        ).fetchall()
        return [_row_to_meeting(row) for row in rows]
    finally:
        conn.close()


def get_last_n_meetings(n: int) -> list[Meeting]:
    """
    Fetch the last N meetings for recurring context.

    Args:
        n: Number of recent meetings to fetch.

    Returns:
        list[Meeting]: The N most recent meetings, newest first.
    """
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM meetings ORDER BY date DESC LIMIT ?", (n,)
        ).fetchall()
        return [_row_to_meeting(row) for row in rows]
    finally:
        conn.close()


def _row_to_meeting(row) -> Meeting:
    """
    Convert a SQLite Row object to a Meeting dataclass.

    Args:
        row: A sqlite3.Row from the meetings table.

    Returns:
        Meeting: Populated Meeting dataclass instance.
    """
    return Meeting(
        id=row["id"],
        title=row["title"],
        date=row["date"],
        audio_path=row["audio_path"],
        transcript=row["transcript"],
        summary=row["summary"],
        action_items=row["action_items"],
        created_at=row["created_at"],
    )
