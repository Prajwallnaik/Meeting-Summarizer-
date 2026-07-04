"""
Tests for the analysis module.

Tests chunker splitting logic, action extractor JSON parsing,
and malformed JSON retry behavior.
"""

import json
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.analysis.chunker import chunk_transcript, _estimate_tokens


FIXTURES_DIR = Path(__file__).parent / "fixtures"


class TestChunker:
    """Tests for the transcript chunker."""

    def test_short_transcript_not_chunked(self):
        """Short transcripts should return as single-element list."""
        short_text = "This is a short meeting transcript. We agreed on the plan."
        result = chunk_transcript(short_text)
        assert len(result) == 1
        assert result[0] == short_text.strip()

    def test_empty_transcript(self):
        """Empty transcripts should return empty list."""
        assert chunk_transcript("") == []
        assert chunk_transcript("   ") == []

    def test_long_transcript_is_chunked(self):
        """Long transcripts should be split into multiple chunks."""
        # Create a transcript that exceeds 3000 tokens (~2300 words)
        long_text = "This is a sentence about the meeting topic. " * 1000
        result = chunk_transcript(long_text, max_tokens=500)
        assert len(result) > 1

    def test_chunks_respect_token_limit(self):
        """Each chunk should not exceed the token limit (approximately)."""
        long_text = "This is a test sentence. " * 500
        max_tokens = 200
        result = chunk_transcript(long_text, max_tokens=max_tokens)

        for chunk in result:
            # Allow some tolerance for the minimum chunk size requirement
            estimated = _estimate_tokens(chunk)
            # Each chunk should be roughly within 2x the limit (due to merging)
            assert estimated < max_tokens * 3

    def test_no_mid_sentence_split(self):
        """Chunks should not split in the middle of a sentence."""
        text = "First sentence here. Second sentence here. Third sentence here. Fourth sentence here."
        result = chunk_transcript(text, max_tokens=50)

        for chunk in result:
            # Each chunk should end with sentence-ending punctuation or be the original
            if len(result) > 1:
                assert chunk.rstrip()[-1] in ".!?" or chunk == text

    def test_estimate_tokens(self):
        """Token estimation should be approximately word_count * 1.3."""
        text = "one two three four five"
        estimated = _estimate_tokens(text)
        assert estimated == int(5 * 1.3)  # 6

    def test_single_element_for_small_input(self):
        """Input within token limit should not be chunked."""
        text = "A simple transcript with just a few words."
        result = chunk_transcript(text, max_tokens=3000)
        assert len(result) == 1


class TestActionExtractor:
    """Tests for action extractor JSON parsing."""

    @patch("src.analysis.action_extractor._call_openrouter")
    def test_valid_json_response(self, mock_call):
        """Should parse valid JSON response correctly."""
        mock_response = json.dumps({
            "summary": "Test summary",
            "action_items": [
                {
                    "task": "Write tests",
                    "owner": "Bob",
                    "deadline": "Thursday",
                    "confidence": "high",
                }
            ],
        })
        mock_call.return_value = mock_response

        from src.analysis.action_extractor import extract_action_items

        result = extract_action_items("Some transcript text")
        assert len(result) == 1
        assert result[0]["task"] == "Write tests"
        assert result[0]["owner"] == "Bob"
        assert result[0]["confidence"] == "high"

    @patch("src.analysis.action_extractor._call_openrouter")
    def test_malformed_json_triggers_retry(self, mock_call):
        """Should retry once if first JSON parse fails."""
        valid_response = json.dumps({
            "summary": "Test",
            "action_items": [
                {
                    "task": "Fix bug",
                    "owner": "Alice",
                    "deadline": "Friday",
                    "confidence": "medium",
                }
            ],
        })
        # First call returns invalid JSON, second returns valid
        mock_call.side_effect = ["this is not json {{{", valid_response]

        from src.analysis.action_extractor import extract_action_items

        result = extract_action_items("Some transcript text")
        assert len(result) == 1
        assert result[0]["task"] == "Fix bug"
        assert mock_call.call_count == 2

    @patch("src.analysis.action_extractor._call_openrouter")
    def test_double_failure_raises_error(self, mock_call):
        """Should raise RuntimeError if JSON parsing fails twice."""
        mock_call.return_value = "not valid json at all"

        from src.analysis.action_extractor import extract_action_items

        with pytest.raises(RuntimeError, match="invalid JSON after 2 attempts"):
            extract_action_items("Some transcript text")

    @patch("src.analysis.action_extractor._call_openrouter")
    def test_empty_action_items(self, mock_call):
        """Should handle response with empty action items list."""
        mock_call.return_value = json.dumps({
            "summary": "Short meeting with no tasks",
            "action_items": [],
        })

        from src.analysis.action_extractor import extract_action_items

        result = extract_action_items("Very short meeting.")
        assert result == []

    @patch("src.analysis.action_extractor._call_openrouter")
    def test_json_with_markdown_fences(self, mock_call):
        """Should handle JSON wrapped in markdown code fences."""
        inner_json = json.dumps({
            "summary": "Test",
            "action_items": [
                {
                    "task": "Deploy app",
                    "owner": "Carol",
                    "deadline": "next week",
                    "confidence": "low",
                }
            ],
        })
        mock_call.return_value = f"```json\n{inner_json}\n```"

        from src.analysis.action_extractor import extract_action_items

        result = extract_action_items("Meeting transcript here")
        assert len(result) == 1
        assert result[0]["task"] == "Deploy app"
