"""
Tests for the transcription module.

Tests transcript_loader with .txt and .vtt files, verifying that
VTT timestamps are stripped correctly. Mocks Whisper for GPU-free testing.
"""

import sys
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.ingestion.transcript_loader import load_transcript


FIXTURES_DIR = Path(__file__).parent / "fixtures"


class TestTranscriptLoaderTxt:
    """Tests for loading plain text transcripts."""

    def test_load_txt_returns_string(self):
        """Loading a .txt file should return a non-empty string."""
        result = load_transcript(str(FIXTURES_DIR / "sample.txt"))
        assert isinstance(result, str)
        assert len(result) > 0

    def test_load_txt_contains_speakers(self):
        """Loaded .txt transcript should contain speaker names."""
        result = load_transcript(str(FIXTURES_DIR / "sample.txt"))
        assert "Alice" in result
        assert "Bob" in result
        assert "Carol" in result

    def test_load_txt_preserves_content(self):
        """Plain text loading should preserve the original content."""
        result = load_transcript(str(FIXTURES_DIR / "sample.txt"))
        assert "sprint review" in result
        assert "authentication module" in result


class TestTranscriptLoaderVtt:
    """Tests for loading VTT transcripts with timestamp stripping."""

    def test_load_vtt_returns_string(self):
        """Loading a .vtt file should return a non-empty string."""
        result = load_transcript(str(FIXTURES_DIR / "sample.vtt"))
        assert isinstance(result, str)
        assert len(result) > 0

    def test_vtt_timestamps_stripped(self):
        """VTT timestamps should be stripped from the output."""
        result = load_transcript(str(FIXTURES_DIR / "sample.vtt"))
        assert "-->" not in result
        assert "00:00:" not in result

    def test_vtt_header_stripped(self):
        """WEBVTT header should be stripped from the output."""
        result = load_transcript(str(FIXTURES_DIR / "sample.vtt"))
        assert "WEBVTT" not in result

    def test_vtt_content_preserved(self):
        """Spoken content should be preserved after stripping timestamps."""
        result = load_transcript(str(FIXTURES_DIR / "sample.vtt"))
        assert "Alice" in result
        assert "sprint review" in result
        assert "Thursday" in result

    def test_vtt_and_txt_same_content(self):
        """VTT and TXT versions should contain the same spoken content."""
        txt_result = load_transcript(str(FIXTURES_DIR / "sample.txt"))
        vtt_result = load_transcript(str(FIXTURES_DIR / "sample.vtt"))

        # Both should contain the same key phrases
        for phrase in ["sprint review", "authentication module", "Thursday", "Wednesday"]:
            assert phrase in txt_result
            assert phrase in vtt_result


class TestTranscriptLoaderErrors:
    """Tests for error handling in transcript loader."""

    def test_file_not_found(self):
        """Should raise FileNotFoundError for missing files."""
        with pytest.raises(FileNotFoundError):
            load_transcript("nonexistent_file.txt")

    def test_unsupported_format(self, tmp_path):
        """Should raise ValueError for unsupported file formats."""
        fake_file = tmp_path / "meeting.mp4"
        fake_file.write_text("fake content")
        with pytest.raises(ValueError, match="Unsupported"):
            load_transcript(str(fake_file))


class TestWhisperTranscriber:
    """Tests for Whisper transcriber with mocked model."""

    @patch("src.transcription.whisper_transcriber.whisper")
    def test_transcribe_returns_text(self, mock_whisper):
        """Transcription should return the text from Whisper result."""
        mock_model = MagicMock()
        mock_model.transcribe.return_value = {"text": "Hello world test transcript."}
        mock_whisper.load_model.return_value = mock_model

        from src.transcription.whisper_transcriber import transcribe_audio

        # Create a temporary file to pass validation
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"fake audio data")
            temp_path = f.name

        result = transcribe_audio(temp_path)
        assert result == "Hello world test transcript."

        # Cleanup
        Path(temp_path).unlink(missing_ok=True)

    @patch("src.transcription.whisper_transcriber.whisper")
    def test_transcribe_uses_model_from_settings(self, mock_whisper):
        """Should use the model size from settings by default."""
        mock_model = MagicMock()
        mock_model.transcribe.return_value = {"text": "test"}
        mock_whisper.load_model.return_value = mock_model

        from src.transcription.whisper_transcriber import transcribe_audio

        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"fake audio data")
            temp_path = f.name

        transcribe_audio(temp_path, model_size="small")
        mock_whisper.load_model.assert_called_with("small")

        Path(temp_path).unlink(missing_ok=True)
