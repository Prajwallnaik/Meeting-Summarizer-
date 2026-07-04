"""
Audio file loader for meeting recordings.

Accepts a file path, validates it exists, and returns it ready for transcription.
"""

from pathlib import Path


def load_audio(file_path: str) -> str:
    """
    Load and validate an audio file path for transcription.

    Args:
        file_path: Path to the audio file (.mp3, .wav, or .m4a).

    Returns:
        str: The validated absolute file path ready for Whisper transcription.

    Raises:
        FileNotFoundError: If the file does not exist at the given path.
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    return str(path.resolve())
