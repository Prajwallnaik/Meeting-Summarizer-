"""
Whisper-based audio transcription module.

Loads a local Whisper model and transcribes audio files to plain text.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from config.settings import settings


def transcribe_audio(audio_path: str, model_size: str = None) -> str:
    """
    Transcribe an audio file using OpenAI's Whisper model.

    Loads the Whisper model (size from settings or override), processes the
    audio file, and returns the transcribed text.

    Args:
        audio_path: Path to the audio file to transcribe.
        model_size: Optional override for Whisper model size.
                    Defaults to settings.whisper_model.

    Returns:
        str: The transcribed text from the audio file.

    Raises:
        FileNotFoundError: If the audio file does not exist.
        RuntimeError: If transcription fails.
    """
    if not Path(audio_path).exists():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    model_name = model_size or settings.whisper_model

    try:
        import whisper

        print(f"Loading Whisper model '{model_name}'... This may take a moment.")
        model = whisper.load_model(model_name)

        print(f"Transcribing '{Path(audio_path).name}'...")
        result = model.transcribe(audio_path)

        transcript = result.get("text", "").strip()
        print("Transcription complete.")
        return transcript

    except ImportError:
        raise RuntimeError(
            "openai-whisper is not installed. "
            "Install it with: pip install openai-whisper"
        )
    except Exception as e:
        raise RuntimeError(f"Transcription failed: {str(e)}") from e
