"""
Configuration module using pydantic-settings.

Loads all configuration values from a .env file and exports a singleton
settings instance used across all modules.
"""

from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # OpenRouter API key for LLM calls
    openrouter_api_key: str = Field(
        default="",
        description="OpenRouter API key for LLM summarization and extraction"
    )

    # HuggingFace token for pyannote speaker diarization
    hf_token: str = Field(
        default="",
        description="HuggingFace token required for pyannote speaker diarization"
    )

    # Whisper model size
    whisper_model: str = Field(
        default="base",
        description="Whisper model size: base, small, medium, or large"
    )

    # LLM model to use via OpenRouter
    llm_model: str = Field(
        default="qwen/qwen3-235b-a22b:free",
        description="LLM model identifier for OpenRouter API"
    )

    # SMTP settings for email export
    smtp_host: str = Field(
        default="smtp.gmail.com",
        description="SMTP server hostname"
    )
    smtp_port: int = Field(
        default=587,
        description="SMTP server port"
    )
    smtp_user: str = Field(
        default="",
        description="SMTP username (email address)"
    )
    smtp_password: str = Field(
        default="",
        description="SMTP password or app password"
    )

    # Notion integration (optional)
    notion_api_key: str = Field(
        default="",
        description="Notion integration API token"
    )
    notion_database_id: str = Field(
        default="",
        description="Notion database ID for meeting pages"
    )

    # SQLite database path
    db_path: str = Field(
        default="data/meetings.db",
        description="Path to SQLite database file"
    )

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


# Singleton settings instance used across all modules
settings = Settings()
