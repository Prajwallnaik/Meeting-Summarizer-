"""
Transcript file loader for .txt, .vtt, and .srt files.

Parses and cleans transcript files, stripping timestamps from VTT/SRT formats.
"""

import re
from pathlib import Path


def load_transcript(file_path: str) -> str:
    """
    Load and parse a transcript file into clean plain text.

    Supports .txt (plain text), .vtt (WebVTT), and .srt (SubRip) formats.
    Strips timestamps and metadata headers, returning only spoken content.

    Args:
        file_path: Path to the transcript file.

    Returns:
        str: Clean plain text transcript as a single string.

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If the file format is not supported.
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    extension = path.suffix.lower()
    content = path.read_text(encoding="utf-8")

    if extension == ".txt":
        return _clean_text(content)
    elif extension == ".vtt":
        return _parse_vtt(content)
    elif extension == ".srt":
        return _parse_srt(content)
    else:
        raise ValueError(f"Unsupported transcript format: {extension}")


def _clean_text(text: str) -> str:
    """
    Clean plain text by stripping extra whitespace.

    Args:
        text: Raw text content.

    Returns:
        str: Cleaned text with normalized whitespace.
    """
    lines = [line.strip() for line in text.strip().split("\n") if line.strip()]
    return "\n".join(lines)


def _parse_vtt(content: str) -> str:
    """
    Parse WebVTT content, stripping timestamps and headers.

    Args:
        content: Raw VTT file content.

    Returns:
        str: Clean transcript text without timestamps or VTT headers.
    """
    lines = content.strip().split("\n")
    text_lines = []

    # VTT timestamp pattern: 00:00:01.000 --> 00:00:05.000
    timestamp_pattern = re.compile(
        r"^\d{2}:\d{2}:\d{2}\.\d{3}\s*-->\s*\d{2}:\d{2}:\d{2}\.\d{3}"
    )

    for line in lines:
        line = line.strip()
        # Skip empty lines, WEBVTT header, NOTE blocks, and timestamp lines
        if not line:
            continue
        if line.upper().startswith("WEBVTT"):
            continue
        if line.upper().startswith("NOTE"):
            continue
        if timestamp_pattern.match(line):
            continue
        # Skip cue identifiers (numeric lines before timestamps)
        if line.isdigit():
            continue
        text_lines.append(line)

    return "\n".join(text_lines)


def _parse_srt(content: str) -> str:
    """
    Parse SubRip (SRT) content, stripping sequence numbers and timestamps.

    Args:
        content: Raw SRT file content.

    Returns:
        str: Clean transcript text without sequence numbers or timestamps.
    """
    lines = content.strip().split("\n")
    text_lines = []

    # SRT timestamp pattern: 00:00:01,000 --> 00:00:05,000
    timestamp_pattern = re.compile(
        r"^\d{2}:\d{2}:\d{2},\d{3}\s*-->\s*\d{2}:\d{2}:\d{2},\d{3}"
    )

    for line in lines:
        line = line.strip()
        if not line:
            continue
        if line.isdigit():
            continue
        if timestamp_pattern.match(line):
            continue
        text_lines.append(line)

    return "\n".join(text_lines)
