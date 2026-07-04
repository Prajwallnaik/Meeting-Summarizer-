"""
Integration tests for the pipeline runner.

Tests the full pipeline with a fixture transcript file,
mocking all external API calls.
"""

import json
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


FIXTURES_DIR = Path(__file__).parent / "fixtures"

# Mock LLM response for testing
MOCK_LLM_RESPONSE = json.dumps({
    "summary": (
        "The team conducted a sprint review. Bob completed the authentication "
        "module. Key decisions include shipping v2.0 by end of sprint and "
        "scheduling a client demo for next Monday."
    ),
    "action_items": [
        {
            "task": "Write the release notes",
            "owner": "Bob",
            "deadline": "Thursday",
            "confidence": "high",
        },
        {
            "task": "Review design mockups for the dashboard",
            "owner": "Carol",
            "deadline": "Wednesday",
            "confidence": "high",
        },
        {
            "task": "Set up the staging environment",
            "owner": "Bob",
            "deadline": "Thursday",
            "confidence": "high",
        },
        {
            "task": "Send client a calendar invite for Monday at 10am",
            "owner": "Carol",
            "deadline": "not specified",
            "confidence": "medium",
        },
    ],
})


class TestPipelineRunner:
    """Integration tests for the pipeline runner."""

    @patch("src.analysis.action_extractor._call_openrouter")
    @patch("src.analysis.summarizer._call_openrouter")
    def test_run_with_txt_file(self, mock_summarizer, mock_extractor):
        """Pipeline should process a .txt transcript and return results."""
        mock_summarizer.return_value = MOCK_LLM_RESPONSE
        mock_extractor.return_value = MOCK_LLM_RESPONSE

        from src.pipeline.runner import run

        result = run(
            file_path=str(FIXTURES_DIR / "sample.txt"),
            export_options={"markdown": False, "email": False, "calendar": False},
        )

        assert "summary" in result
        assert isinstance(result["summary"], str)
        assert len(result["summary"]) > 0

    @patch("src.analysis.action_extractor._call_openrouter")
    @patch("src.analysis.summarizer._call_openrouter")
    def test_run_returns_action_items(self, mock_summarizer, mock_extractor):
        """Pipeline should return a non-empty list of action items."""
        mock_summarizer.return_value = MOCK_LLM_RESPONSE
        mock_extractor.return_value = MOCK_LLM_RESPONSE

        from src.pipeline.runner import run

        result = run(
            file_path=str(FIXTURES_DIR / "sample.txt"),
            export_options={},
        )

        assert "action_items" in result
        assert isinstance(result["action_items"], list)
        assert len(result["action_items"]) > 0

    @patch("src.analysis.action_extractor._call_openrouter")
    @patch("src.analysis.summarizer._call_openrouter")
    def test_run_action_items_have_required_keys(self, mock_summarizer, mock_extractor):
        """Each action item should have task, owner, deadline, confidence."""
        mock_summarizer.return_value = MOCK_LLM_RESPONSE
        mock_extractor.return_value = MOCK_LLM_RESPONSE

        from src.pipeline.runner import run

        result = run(
            file_path=str(FIXTURES_DIR / "sample.txt"),
            export_options={},
        )

        required_keys = {"task", "owner", "deadline", "confidence"}
        for item in result["action_items"]:
            assert required_keys.issubset(item.keys())

    @patch("src.analysis.action_extractor._call_openrouter")
    @patch("src.analysis.summarizer._call_openrouter")
    def test_run_saves_to_database(self, mock_summarizer, mock_extractor):
        """Pipeline should save the meeting to the database and return an ID."""
        mock_summarizer.return_value = MOCK_LLM_RESPONSE
        mock_extractor.return_value = MOCK_LLM_RESPONSE

        from src.pipeline.runner import run

        result = run(
            file_path=str(FIXTURES_DIR / "sample.txt"),
            export_options={},
        )

        assert "meeting_id" in result
        assert isinstance(result["meeting_id"], int)
        assert result["meeting_id"] > 0

    @patch("src.analysis.action_extractor._call_openrouter")
    @patch("src.analysis.summarizer._call_openrouter")
    def test_run_with_markdown_export(self, mock_summarizer, mock_extractor):
        """Pipeline should generate a markdown file when requested."""
        mock_summarizer.return_value = MOCK_LLM_RESPONSE
        mock_extractor.return_value = MOCK_LLM_RESPONSE

        from src.pipeline.runner import run

        result = run(
            file_path=str(FIXTURES_DIR / "sample.txt"),
            export_options={"markdown": True},
        )

        assert "exports" in result
        assert "markdown" in result["exports"]
        assert result["exports"]["markdown"].endswith(".md")
        assert Path(result["exports"]["markdown"]).exists()

    def test_run_with_invalid_file(self):
        """Pipeline should raise an error for invalid files."""
        from src.pipeline.runner import run

        with pytest.raises(FileNotFoundError):
            run(file_path="nonexistent_file.txt", export_options={})

    @patch("src.analysis.action_extractor._call_openrouter")
    @patch("src.analysis.summarizer._call_openrouter")
    def test_run_returns_transcript(self, mock_summarizer, mock_extractor):
        """Pipeline should include the transcript in results."""
        mock_summarizer.return_value = MOCK_LLM_RESPONSE
        mock_extractor.return_value = MOCK_LLM_RESPONSE

        from src.pipeline.runner import run

        result = run(
            file_path=str(FIXTURES_DIR / "sample.txt"),
            export_options={},
        )

        assert "transcript" in result
        assert "Alice" in result["transcript"]
        assert "sprint review" in result["transcript"]
