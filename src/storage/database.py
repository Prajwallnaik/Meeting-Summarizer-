"""
SQLite database connection and schema initialization.

Creates the meetings table on first run and exposes a get_connection() function.
"""

import sqlite3
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from config.settings import settings


# SQL to create the meetings table
CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS meetings (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    date        TEXT NOT NULL,
    audio_path  TEXT,
    transcript  TEXT NOT NULL,
    summary     TEXT NOT NULL,
    action_items TEXT NOT NULL,
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


def get_connection() -> sqlite3.Connection:
    """
    Create and return a SQLite database connection.

    Automatically creates the database file and parent directories if they
    do not exist. Initializes the meetings table on first run.

    Returns:
        sqlite3.Connection: Active database connection with row_factory set.
    """
    db_path = Path(settings.db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute(CREATE_TABLE_SQL)
    conn.commit()
    return conn
