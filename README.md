# 🎙️ Meeting Summarizer & Action Item Extractor

An AI-powered meeting summarizer that accepts audio recordings or text transcripts as input and outputs a structured summary, extracted action items (with owner and deadline), and optional exports to markdown, email, or calendar. Built as a production-grade, modular Python application.

## Features

- **Audio Transcription** — Automatic speech-to-text using OpenAI Whisper (local, free)
- **Speaker Diarization** — Identify who said what using pyannote.audio
- **AI Summarization** — Concise meeting summaries via OpenRouter (free LLM tier)
- **Action Item Extraction** — Automatically extract tasks with owner, deadline, and confidence level
- **Multiple Export Formats** — Markdown, email follow-ups, calendar .ics files, and Notion
- **Meeting History** — SQLite database for storing and retrieving past meetings
- **Streamlit UI** — Clean, interactive web interface for easy use
- **Recurring Context** — Memory of previous meetings to track carried-over action items

## Setup

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd meeting-summarizer
```

### 2. Create your `.env` file

```bash
cp config/.env.example .env
```

Edit `.env` and fill in your API keys (see below for how to get them).

### 3. Install dependencies

```bash
make install
```

Or manually:

```bash
pip install -r requirements.txt
```

### 4. Run the app

```bash
make run
```

Or manually:

```bash
streamlit run app/main.py
```

## Getting API Keys

### OpenRouter API Key (Required)

1. Go to [https://openrouter.ai](https://openrouter.ai)
2. Sign up for a free account
3. Navigate to API Keys in your dashboard
4. Create a new key and paste it into your `.env` as `OPENROUTER_API_KEY`
5. The app uses free models (`qwen/qwen3-235b-a22b:free`) — no payment required

### HuggingFace Token (Optional — for speaker diarization)

1. Go to [https://huggingface.co/settings/tokens](https://huggingface.co/settings/tokens)
2. Create a free access token
3. Accept the model terms at [https://huggingface.co/pyannote/speaker-diarization-3.1](https://huggingface.co/pyannote/speaker-diarization-3.1)
4. Paste the token into your `.env` as `HF_TOKEN`

## Project Structure

```
├── src/
│   ├── ingestion/        # File validation and loading
│   ├── transcription/    # Whisper transcription and speaker diarization
│   ├── analysis/         # LLM summarization and action extraction
│   ├── storage/          # SQLite database and models
│   ├── export/           # Markdown, email, calendar, and Notion exports
│   └── pipeline/         # Main orchestrator
├── app/                  # Streamlit UI
├── tests/                # Pytest test suite
├── config/               # Settings and .env configuration
└── data/                 # Uploads and outputs (auto-created)
```

## Running Tests

```bash
make test
```

## Linting

```bash
make lint
```

## Screenshots

_Coming soon_
