"""
Speaker diarization module using pyannote.audio.

Identifies who spoke when in an audio recording using the
pyannote/speaker-diarization-3.1 pipeline.
"""

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from config.settings import settings

logger = logging.getLogger(__name__)


def diarize_audio(audio_path: str) -> list[dict]:
    """
    Perform speaker diarization on an audio file.

    Uses pyannote.audio Pipeline with the speaker-diarization-3.1 model.
    Requires a valid HuggingFace token in settings.

    Args:
        audio_path: Path to the audio file to diarize.

    Returns:
        list[dict]: List of diarization segments, each containing:
            - speaker (str): Speaker label (e.g., "SPEAKER_00")
            - start (float): Segment start time in seconds
            - end (float): Segment end time in seconds
        Returns an empty list if diarization is unavailable.
    """
    if not settings.hf_token:
        logger.warning(
            "HuggingFace token not set. Skipping speaker diarization. "
            "Set HF_TOKEN in your .env file to enable this feature."
        )
        return []

    try:
        from pyannote.audio import Pipeline

        print("Loading speaker diarization model... This may take a moment.")
        pipeline = Pipeline.from_pretrained(
            "pyannote/speaker-diarization-3.1",
            use_auth_token=settings.hf_token,
        )

        print(f"Diarizing '{Path(audio_path).name}'...")
        diarization = pipeline(audio_path)

        segments = []
        for turn, _, speaker in diarization.itertracks(yield_label=True):
            segments.append({
                "speaker": speaker,
                "start": round(turn.start, 2),
                "end": round(turn.end, 2),
            })

        print(f"Diarization complete. Found {len(set(s['speaker'] for s in segments))} speakers.")
        return segments

    except ImportError:
        logger.warning(
            "pyannote.audio is not installed. Skipping diarization. "
            "Install it with: pip install pyannote.audio"
        )
        return []
    except Exception as e:
        logger.warning(f"Diarization failed: {str(e)}. Proceeding without speaker labels.")
        return []
