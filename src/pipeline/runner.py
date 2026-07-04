"""
Pipeline orchestrator module.

This is the main orchestrator — the only file that imports from all other
modules. Coordinates the full meeting analysis workflow from file ingestion
through export.
"""

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from config.settings import settings
from src.ingestion.validator import validate_file, is_audio_file, is_transcript_file
from src.ingestion.audio_loader import load_audio
from src.ingestion.transcript_loader import load_transcript
from src.transcription.whisper_transcriber import transcribe_audio
from src.transcription.diarizer import diarize_audio
from src.transcription.merger import merge_transcript_with_diarization
from src.analysis.summarizer import summarize_transcript
from src.analysis.action_extractor import extract_action_items
from src.storage.models import Meeting, ActionItem, RunResult
from src.storage.meeting_repo import save_meeting
from src.export.markdown_exporter import export_to_markdown
from src.export.email_sender import send_followup_email, format_followup_body
from src.export.calendar_exporter import export_to_calendar
from src.export.notion_exporter import export_to_notion


def run(
    file_path: str,
    export_options: dict = None,
    enable_diarization: bool = False,
    title: str = None,
) -> dict:
    """
    Run the full meeting analysis pipeline.

    Orchestrates the complete flow:
    1. Validate the input file
    2. Transcribe audio (if audio) or load transcript (if text)
    3. Optionally diarize and merge speaker labels
    4. Summarize and extract action items in parallel
    5. Save results to SQLite
    6. Run requested exports

    Args:
        file_path: Path to the meeting file (audio or text).
        export_options: Dict of export flags. Keys:
            - markdown (bool): Save as markdown file
            - email (bool): Send follow-up email
            - email_recipients (list[str]): Email addresses
            - calendar (bool): Export to .ics file
            - notion (bool): Export to Notion
        enable_diarization: Whether to run speaker diarization (audio only).
        title: Optional meeting title. Defaults to filename.

    Returns:
        dict: Result containing summary, action_items, and export file paths.

    Raises:
        ValueError: If the file is invalid.
        RuntimeError: If any processing step fails.
    """
    if export_options is None:
        export_options = {}

    # Ensure data directories exist
    Path("data/uploads").mkdir(parents=True, exist_ok=True)
    Path("data/outputs").mkdir(parents=True, exist_ok=True)

    # Step 1: Validate file
    print("Validating file...")
    validated_path = validate_file(file_path)

    # Step 2: Get transcript
    transcript = ""
    audio_path = None

    if is_audio_file(validated_path):
        # Transcribe audio
        print("Transcribing audio...")
        audio_path = load_audio(validated_path)
        transcript = transcribe_audio(audio_path)

        # Step 3: Optionally diarize and merge
        if enable_diarization:
            print("Running speaker diarization...")
            diarization_segments = diarize_audio(audio_path)
            if diarization_segments:
                transcript = merge_transcript_with_diarization(
                    transcript, diarization_segments
                )

    elif is_transcript_file(validated_path):
        # Load text transcript
        print("Loading transcript...")
        transcript = load_transcript(validated_path)

    if not transcript.strip():
        raise RuntimeError("Could not extract any text from the provided file.")

    # Step 4: Run summarizer and action extractor in parallel
    print("Analyzing meeting content...")
    summary = ""
    action_items_raw = []

    with ThreadPoolExecutor(max_workers=2) as executor:
        summary_future = executor.submit(summarize_transcript, transcript)
        actions_future = executor.submit(extract_action_items, transcript)

        summary = summary_future.result()
        action_items_raw = actions_future.result()

    # Convert to ActionItem dataclasses
    action_items = [
        ActionItem(
            task=item.get("task", ""),
            owner=item.get("owner", "unassigned"),
            deadline=item.get("deadline", "not specified"),
            confidence=item.get("confidence", "low"),
        )
        for item in action_items_raw
    ]

    # Step 5: Save to SQLite
    print("Saving to database...")
    meeting_title = title or Path(file_path).stem.replace("_", " ").title()
    meeting = Meeting(
        title=meeting_title,
        date=datetime.now().strftime("%Y-%m-%d"),
        transcript=transcript,
        summary=summary,
        action_items=json.dumps(action_items_raw),
        audio_path=audio_path,
        created_at=datetime.now().isoformat(),
    )
    meeting_id = save_meeting(meeting)

    # Step 6: Run exports
    print("Running exports...")
    exports = {}

    if export_options.get("markdown", False):
        md_path = export_to_markdown(summary, action_items_raw, title=meeting_title)
        exports["markdown"] = md_path

    if export_options.get("calendar", False):
        ics_path = export_to_calendar(action_items_raw, title=meeting_title)
        if ics_path:
            exports["calendar"] = ics_path

    if export_options.get("email", False):
        recipients = export_options.get("email_recipients", [])
        if recipients:
            try:
                subject = f"[Meeting Follow-up] {meeting_title}"
                body = format_followup_body(summary, action_items_raw)
                send_followup_email(recipients, subject, body)
                exports["email"] = "sent"
            except RuntimeError as e:
                exports["email"] = f"failed: {str(e)}"

    if export_options.get("notion", False):
        try:
            page_url = export_to_notion(
                summary, action_items_raw, title=meeting_title
            )
            exports["notion"] = page_url
        except RuntimeError as e:
            exports["notion"] = f"failed: {str(e)}"

    print("Pipeline complete!")

    # Build result
    result = {
        "summary": summary,
        "action_items": action_items_raw,
        "transcript": transcript,
        "meeting_id": meeting_id,
        "exports": exports,
    }

    return result
