"""
File validation for uploaded meeting files.

Validates file extension and size before processing.
"""

from pathlib import Path


# Allowed file extensions for upload
ALLOWED_EXTENSIONS = {".mp3", ".wav", ".m4a", ".txt", ".vtt", ".srt"}

# Maximum file size in bytes (100 MB)
MAX_FILE_SIZE = 100 * 1024 * 1024


def validate_file(file_path: str) -> str:
    """
    Validate an uploaded file for extension and size constraints.

    Args:
        file_path: Path to the file to validate.

    Returns:
        str: The validated file path.

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If the file extension is not allowed or file is too large.
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    # Check extension
    extension = path.suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type: '{extension}'. "
            f"Allowed types: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
        )

    # Check file size
    file_size = path.stat().st_size
    if file_size > MAX_FILE_SIZE:
        size_mb = file_size / (1024 * 1024)
        raise ValueError(
            f"File too large: {size_mb:.1f} MB. Maximum allowed size is 100 MB."
        )

    return str(path)


def is_audio_file(file_path: str) -> bool:
    """
    Check if the file is an audio file based on its extension.

    Args:
        file_path: Path to the file.

    Returns:
        bool: True if the file is an audio file (.mp3, .wav, .m4a).
    """
    return Path(file_path).suffix.lower() in {".mp3", ".wav", ".m4a"}


def is_transcript_file(file_path: str) -> bool:
    """
    Check if the file is a text transcript file based on its extension.

    Args:
        file_path: Path to the file.

    Returns:
        bool: True if the file is a transcript file (.txt, .vtt, .srt).
    """
    return Path(file_path).suffix.lower() in {".txt", ".vtt", ".srt"}
