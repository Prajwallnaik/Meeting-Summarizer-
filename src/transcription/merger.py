"""
Transcript and diarization merger module.

Merges raw transcript text with speaker diarization segments to produce
a speaker-labeled transcript.
"""

import re


def merge_transcript_with_diarization(
    transcript: str,
    diarization_segments: list[dict],
    audio_duration: float = None,
) -> str:
    """
    Merge a plain transcript with speaker diarization segments.

    Uses timestamp-based alignment to assign speaker labels to sentences.
    If diarization segments are empty, returns the transcript unchanged.

    Args:
        transcript: Raw transcribed text from Whisper.
        diarization_segments: List of dicts with 'speaker', 'start', 'end' keys.
        audio_duration: Total duration of the audio in seconds. If None,
                       estimated from the last diarization segment.

    Returns:
        str: Speaker-labeled transcript, or original transcript if no
             diarization data is available.
    """
    if not diarization_segments:
        return transcript

    # Estimate audio duration from last segment if not provided
    if audio_duration is None:
        audio_duration = max(seg["end"] for seg in diarization_segments)

    # Split transcript into sentences
    sentences = _split_into_sentences(transcript)
    if not sentences:
        return transcript

    # Calculate total character count for timestamp estimation
    total_chars = sum(len(s) for s in sentences)

    # Assign speaker labels to each sentence
    labeled_lines = []
    char_position = 0

    for sentence in sentences:
        # Estimate timestamp based on character position
        fraction = char_position / total_chars if total_chars > 0 else 0
        estimated_time = fraction * audio_duration

        # Find the diarization segment that contains this timestamp
        speaker = _find_speaker_at_time(estimated_time, diarization_segments)
        labeled_lines.append((speaker, sentence))

        char_position += len(sentence)

    # Collapse consecutive sentences from the same speaker
    return _collapse_speakers(labeled_lines)


def _split_into_sentences(text: str) -> list[str]:
    """
    Split text into sentences.

    Args:
        text: Raw transcript text.

    Returns:
        list[str]: List of individual sentences.
    """
    # Split on sentence-ending punctuation followed by space or newline
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    return [s.strip() for s in sentences if s.strip()]


def _find_speaker_at_time(timestamp: float, segments: list[dict]) -> str:
    """
    Find which speaker was talking at a given timestamp.

    Args:
        timestamp: The estimated time in seconds.
        segments: List of diarization segments.

    Returns:
        str: The speaker label, or "UNKNOWN" if no segment matches.
    """
    for segment in segments:
        if segment["start"] <= timestamp <= segment["end"]:
            return segment["speaker"]

    # If no exact match, find the closest segment
    closest = min(segments, key=lambda s: abs(s["start"] - timestamp))
    return closest["speaker"]


def _collapse_speakers(labeled_lines: list[tuple[str, str]]) -> str:
    """
    Collapse consecutive lines from the same speaker into paragraphs.

    Args:
        labeled_lines: List of (speaker, sentence) tuples.

    Returns:
        str: Formatted transcript with speaker labels.
    """
    if not labeled_lines:
        return ""

    result = []
    current_speaker = labeled_lines[0][0]
    current_text = [labeled_lines[0][1]]

    for speaker, sentence in labeled_lines[1:]:
        if speaker == current_speaker:
            current_text.append(sentence)
        else:
            result.append(f"{current_speaker}: {' '.join(current_text)}")
            current_speaker = speaker
            current_text = [sentence]

    # Don't forget the last group
    result.append(f"{current_speaker}: {' '.join(current_text)}")

    return "\n".join(result)
