"""
Streamlit main application for the Meeting Summarizer.

Provides a two-column layout with file upload, processing options,
and results display.
"""

import sys
import tempfile
from pathlib import Path

import streamlit as st

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.components import summary_card, action_items_table, export_status
from src.pipeline.runner import run


def main() -> None:
    """
    Run the Streamlit Meeting Summarizer application.

    Layout:
    - Left column: File upload, model options, export checkboxes
    - Right column: Results area with summary, action items, and exports
    """
    st.set_page_config(
        page_title="Meeting Summarizer",
        layout="wide",
        page_icon="🎙️",
    )

    # Header
    st.title("🎙️ Meeting Summarizer & Action Item Extractor")
    st.caption(
        "Upload a meeting recording or transcript to get a structured "
        "summary and action items."
    )

    # Initialize session state
    if "results" not in st.session_state:
        st.session_state.results = None
    if "processing" not in st.session_state:
        st.session_state.processing = False

    # Two-column layout
    left_col, right_col = st.columns([1, 2])

    with left_col:
        # File upload section
        st.subheader("Upload")
        uploaded_file = st.file_uploader(
            "Choose a meeting file",
            type=["mp3", "wav", "m4a", "txt", "vtt", "srt"],
            help="Upload an audio recording or text transcript",
        )

        # Options section
        st.subheader("Options")
        whisper_model = st.selectbox(
            "Whisper model size",
            options=["base", "small", "medium"],
            help="Larger models are more accurate but slower",
        )

        enable_diarization = st.checkbox(
            "Enable speaker diarization",
            value=False,
            help="Identify who said what (slower, requires HuggingFace token)",
        )

        # Export section
        st.subheader("Export")
        export_markdown = st.checkbox("Save as Markdown", value=True)
        export_email = st.checkbox("Send follow-up email")
        export_calendar = st.checkbox("Export to calendar (.ics)")

        # Email recipient input
        email_recipient = ""
        if export_email:
            email_recipient = st.text_input(
                "Recipient email address",
                placeholder="team@company.com",
            )

        # Analyze button
        analyze_clicked = st.button(
            "Analyze Meeting",
            type="primary",
            use_container_width=True,
            disabled=uploaded_file is None,
        )

    with right_col:
        if analyze_clicked and uploaded_file is not None:
            # Save uploaded file to temp location
            with tempfile.NamedTemporaryFile(
                delete=False,
                suffix=Path(uploaded_file.name).suffix,
                dir="data/uploads",
            ) as tmp_file:
                tmp_file.write(uploaded_file.getvalue())
                tmp_path = tmp_file.name

            # Build export options
            export_options = {
                "markdown": export_markdown,
                "email": export_email,
                "email_recipients": [email_recipient] if email_recipient else [],
                "calendar": export_calendar,
            }

            # Process the file
            with st.spinner("Processing your meeting..."):
                try:
                    results = run(
                        file_path=tmp_path,
                        export_options=export_options,
                        enable_diarization=enable_diarization,
                        title=Path(uploaded_file.name).stem.replace("_", " ").title(),
                    )
                    st.session_state.results = results
                except Exception as e:
                    st.error(f"Error processing meeting: {str(e)}")
                    st.session_state.results = None

        # Display results
        if st.session_state.results:
            results = st.session_state.results

            # Summary card
            summary_card(results.get("summary", ""))

            st.divider()

            # Action items table
            action_items_table(results.get("action_items", []))

            st.divider()

            # Export status
            export_status(results.get("exports", {}))

            # Download button for markdown
            if "markdown" in results.get("exports", {}):
                md_path = results["exports"]["markdown"]
                md_file = Path(md_path)
                if md_file.exists():
                    st.download_button(
                        label="📥 Download Markdown",
                        data=md_file.read_text(encoding="utf-8"),
                        file_name=md_file.name,
                        mime="text/markdown",
                    )
        else:
            st.info("Upload a file and click Analyze to get started.")


if __name__ == "__main__":
    main()
