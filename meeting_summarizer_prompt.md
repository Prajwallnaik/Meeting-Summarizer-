# Meeting Summarizer & Action Item Extractor — Build Prompt

## Project overview

Build a production-grade AI-powered meeting summarizer that accepts audio recordings or text transcripts as input and outputs a structured summary, extracted action items (with owner and deadline), and optional exports to markdown, email, or calendar.

This is a portfolio-quality Python project structured like a real AI engineering codebase — modular, config-driven, and testable.

---

## Tech stack

- **Transcription**: `openai-whisper` (local, free)
- **Speaker diarization**: `pyannote.audio` (local, free, requires HuggingFace token)
- **LLM**: OpenRouter API using `qwen/qwen3-235b-a22b:free` or `meta-llama/llama-3.3-70b-instruct:free`
- **UI**: Streamlit
- **Storage**: SQLite via Python's built-in `sqlite3`
- **Config**: `pydantic-settings` with `.env` file
- **Export**: `smtplib` (email), `icalendar` (calendar .ics), plain markdown
- **Testing**: `pytest`
- **Linting**: `ruff`

---

## File structure to generate

Generate every file listed below. Do not skip any file.

```
meeting-summarizer/
├── src/
│   ├── ingestion/
│   │   ├── __init__.py
│   │   ├── audio_loader.py
│   │   ├── transcript_loader.py
│   │   └── validator.py
│   ├── transcription/
│   │   ├── __init__.py
│   │   ├── whisper_transcriber.py
│   │   ├── diarizer.py
│   │   └── merger.py
│   ├── analysis/
│   │   ├── __init__.py
│   │   ├── summarizer.py
│   │   ├── action_extractor.py
│   │   ├── chunker.py
│   │   └── prompt_templates.py
│   ├── storage/
│   │   ├── __init__.py
│   │   ├── database.py
│   │   ├── meeting_repo.py
│   │   └── models.py
│   ├── export/
│   │   ├── __init__.py
│   │   ├── markdown_exporter.py
│   │   ├── email_sender.py
│   │   ├── calendar_exporter.py
│   │   └── notion_exporter.py
│   └── pipeline/
│       ├── __init__.py
│       └── runner.py
├── app/
│   ├── main.py
│   └── components.py
├── tests/
│   ├── test_transcription.py
│   ├── test_analysis.py
│   ├── test_pipeline.py
│   └── fixtures/
├── data/
│   ├── uploads/
│   └── outputs/
├── config/
│   ├── settings.py
│   └── .env.example
├── .env
├── .gitignore
├── requirements.txt
├── Makefile
└── README.md
```

---

## Module-by-module specifications

### `config/settings.py`
- Use `pydantic-settings` `BaseSettings` to load all config from `.env`
- Fields: `openrouter_api_key`, `hf_token` (HuggingFace), `whisper_model` (default: `"base"`), `smtp_host`, `smtp_port`, `smtp_user`, `smtp_password`, `notion_api_key`, `notion_database_id`, `db_path` (default: `"data/meetings.db"`)
- Export a singleton `settings` instance used across all modules

### `config/.env.example`
- Show all required env variable names with placeholder values and comments explaining each

---

### `src/ingestion/validator.py`
- Validate uploaded files: check extension is in allowed list (`.mp3`, `.wav`, `.m4a`, `.txt`, `.vtt`, `.srt`)
- Check file size does not exceed 100MB
- Raise descriptive `ValueError` on failure

### `src/ingestion/audio_loader.py`
- Accept a file path
- Return the path validated and ready for transcription
- Handle file-not-found gracefully

### `src/ingestion/transcript_loader.py`
- Accept `.txt`, `.vtt`, or `.srt` file path
- Parse and return clean plain text (strip VTT/SRT timestamps if present)
- Return a single string of the full transcript

---

### `src/transcription/whisper_transcriber.py`
- Load a local Whisper model using the `whisper` library
- Accept audio file path and model size from settings
- Return transcribed text as a plain string
- Print a loading message so the user knows it's working

### `src/transcription/diarizer.py`
- Use `pyannote.audio` `Pipeline` with model `"pyannote/speaker-diarization-3.1"`
- Authenticate using `hf_token` from settings
- Accept audio file path
- Return a list of dicts: `[{"speaker": "SPEAKER_00", "start": 0.5, "end": 12.3}, ...]`

### `src/transcription/merger.py`
- Accept transcript text (string) and diarization segments (list of dicts)
- Merge them into a speaker-labeled transcript string like:
  `"SPEAKER_00: We should ship by Friday.\nSPEAKER_01: I'll handle the tests."`
- If diarization is not available, return the original transcript unchanged

---

### `src/analysis/prompt_templates.py`
- Define all prompts as module-level string constants, not inside functions
- `SYSTEM_PROMPT`: instructs the LLM to return only valid JSON with keys `summary` (string) and `action_items` (list of objects with `task`, `owner`, `deadline`, `confidence`)
- `FOLLOWUP_EMAIL_PROMPT`: instructs the LLM to draft a professional follow-up email given a summary and action items list
- `CONTEXT_AWARE_PROMPT`: variant that accepts previous meeting action items to check for carry-overs
- The JSON schema must be fully specified inside the system prompt so the model knows exactly what to return

### `src/analysis/chunker.py`
- Accept a transcript string and a `max_tokens` integer (default 3000)
- Split by paragraph or sentence boundaries, never mid-sentence
- Return a list of transcript chunks

### `src/analysis/summarizer.py`
- Call OpenRouter API using `requests`
- Use model from settings (default `qwen/qwen3-235b-a22b:free`)
- If transcript is long, chunk it, summarize each chunk, then synthesize a final summary
- Return summary as a plain string

### `src/analysis/action_extractor.py`
- Call OpenRouter API
- Return parsed list of action item dicts: `{"task": str, "owner": str, "deadline": str, "confidence": "high"|"medium"|"low"}`
- Validate that the response is valid JSON before returning; retry once if parsing fails

---

### `src/storage/models.py`
- Define `Meeting` dataclass with fields: `id`, `title`, `date`, `audio_path`, `transcript`, `summary`, `action_items` (JSON string), `created_at`
- Define `ActionItem` dataclass with fields: `task`, `owner`, `deadline`, `confidence`

### `src/storage/database.py`
- Create SQLite connection using `db_path` from settings
- Create `meetings` table if it does not exist on first run
- Expose `get_connection()` function

### `src/storage/meeting_repo.py`
- `save_meeting(meeting: Meeting) -> int` — insert and return row id
- `get_meeting(id: int) -> Meeting` — fetch by id
- `get_all_meetings() -> list[Meeting]` — fetch all, ordered by date desc
- `get_last_n_meetings(n: int) -> list[Meeting]` — for recurring context

---

### `src/export/markdown_exporter.py`
- Accept summary string and list of action items
- Write a formatted `.md` file to `data/outputs/`
- Filename pattern: `meeting_YYYYMMDD_HHMMSS.md`
- Format: title, date, summary section, action items table with columns Task / Owner / Deadline / Confidence

### `src/export/email_sender.py`
- Use `smtplib` and `email.mime` to send via Gmail SMTP
- Accept recipient list, subject, and body (plain text + optional HTML)
- Load credentials from settings
- Gracefully handle auth errors with a clear message

### `src/export/calendar_exporter.py`
- Use `icalendar` library
- Accept list of action items with deadlines
- Create one `VTODO` or `VEVENT` per action item where deadline is not `"not specified"`
- Save `.ics` file to `data/outputs/`

### `src/export/notion_exporter.py`
- Use `requests` to call Notion API v1
- Create a new page in the configured database
- Page title = meeting title + date
- Properties: Summary (rich text), Action Items (table or bulleted list), Date

---

### `src/pipeline/runner.py`
- This is the main orchestrator — it is the only file that imports from all other modules
- `run(file_path: str, export_options: dict) -> dict` function
- Flow:
  1. Validate file
  2. If audio: transcribe with Whisper, then diarize and merge
  3. If text: load and clean transcript
  4. Chunk if needed
  5. Run summarizer and action extractor in parallel using `concurrent.futures.ThreadPoolExecutor`
  6. Save to SQLite
  7. Run requested exports based on `export_options` dict
  8. Return result dict with summary, action items, file paths of exports

---

### `app/main.py`
- Streamlit app with a clean two-column layout
- Left column: file uploader, model selector, export checkboxes (markdown, email, calendar)
- Right column: results area showing summary and action items table
- Show a spinner while processing
- After processing: show download button for markdown output
- Handle errors gracefully with `st.error()`

### `app/components.py`
- `action_items_table(items: list) -> None` — render action items as a styled `st.dataframe` with color-coded confidence column
- `summary_card(summary: str) -> None` — render summary in a styled `st.info` box
- `export_status(results: dict) -> None` — show success/failure badges for each export

---

### `tests/test_transcription.py`
- Test `transcript_loader` with a sample `.txt` and `.vtt` file from `tests/fixtures/`
- Test that VTT timestamps are stripped correctly
- Mock Whisper so tests don't require a GPU

### `tests/test_analysis.py`
- Test `chunker` splits correctly at boundaries and does not exceed token limit
- Test `action_extractor` JSON parsing with a mock OpenRouter response
- Test that malformed JSON triggers a retry

### `tests/test_pipeline.py`
- Integration test: run `runner.run()` with a fixture transcript file
- Assert output contains `summary` key and `action_items` is a non-empty list
- Mock all external API calls

---

### `tests/fixtures/`
- `sample.txt` — a short fake meeting transcript (5–10 lines, plain text)
- `sample.vtt` — same content in VTT format with timestamps

---

### `requirements.txt`
Include exact package names (no version pins needed):
- `openai-whisper`
- `pyannote.audio`
- `torch`
- `requests`
- `pydantic-settings`
- `python-dotenv`
- `streamlit`
- `icalendar`
- `pytest`
- `ruff`

---

### `Makefile`
Targets:
- `make install` — pip install requirements
- `make run` — launch Streamlit app
- `make test` — run pytest with verbose flag
- `make lint` — run ruff on `src/` and `app/`
- `make clean` — delete `data/uploads/*` and `data/outputs/*`

---

### `.gitignore`
Must include: `.env`, `data/uploads/`, `data/outputs/`, `data/meetings.db`, `__pycache__/`, `*.pyc`, `.pytest_cache/`, `~/.cache/whisper`

---

### `README.md`
Include:
- Project description (2–3 sentences)
- Features list (bullet points)
- Setup instructions: clone → create `.env` from `.env.example` → `make install` → `make run`
- How to get a free HuggingFace token for pyannote
- How to get a free OpenRouter API key
- Screenshot placeholder section

---

## Key architectural rules to follow

1. No module should import from a sibling module at the same level — all cross-module calls go through `pipeline/runner.py`
2. All prompts live only in `prompt_templates.py` — no hardcoded prompt strings anywhere else
3. All config values come only from `config/settings.py` — no raw `os.getenv()` calls in other files
4. `data/uploads/` and `data/outputs/` directories must be created automatically if they do not exist
5. Every function must have a docstring
6. Use type hints on all function signatures
7. All API calls must be wrapped in try/except with meaningful error messages

---

## Confidence scoring logic

When extracting action items, the LLM must assign confidence as follows (instruct it in the prompt):
- `high` — task is clearly stated, owner is explicitly named, deadline is specific
- `medium` — task is clear but owner or deadline is inferred or vague
- `low` — task, owner, or deadline is ambiguous or missing

---

## Sample output format (for reference)

The final output dict returned by `runner.run()` should look like:

```
{
  "summary": "The team agreed to ship v2.0 by end of sprint...",
  "action_items": [
    {
      "task": "Write unit tests for auth module",
      "owner": "Ravi",
      "deadline": "2024-07-05",
      "confidence": "high"
    },
    {
      "task": "Review design mockups",
      "owner": "unassigned",
      "deadline": "not specified",
      "confidence": "low"
    }
  ],
  "exports": {
    "markdown": "data/outputs/meeting_20240701_143022.md",
    "calendar": "data/outputs/meeting_20240701_143022.ics"
  }
}
```

---

## Exact prompt strings to use in `prompt_templates.py`

Write these exactly as shown. Do not paraphrase or shorten them.

### `SYSTEM_PROMPT`

```
You are an expert meeting analyst. You will be given a meeting transcript, which may include speaker labels.

Your job is to extract two things:
1. A concise summary of the meeting (3-5 sentences covering context, key decisions, and outcomes).
2. A list of action items — every commitment, task, or follow-up mentioned.

For each action item extract:
- task: what needs to be done (be specific, use the speaker's own words where possible)
- owner: the person responsible by name. If no name was mentioned, use "unassigned"
- deadline: the specific date or relative time mentioned (e.g. "end of sprint", "next Friday"). If none was mentioned, use "not specified"
- confidence: "high" if task, owner and deadline are all explicit. "medium" if task is clear but owner or deadline is inferred or vague. "low" if any of the three are ambiguous or missing.

Return ONLY a valid JSON object. No preamble. No explanation. No markdown fences. No trailing text.

The JSON must follow this exact schema:
{
  "summary": "<string>",
  "action_items": [
    {
      "task": "<string>",
      "owner": "<string>",
      "deadline": "<string>",
      "confidence": "high" | "medium" | "low"
    }
  ]
}
```

### `CHUNK_SUMMARY_PROMPT`

Used when the transcript is too long and must be processed in chunks. Each chunk gets this prompt:

```
You are summarizing one segment of a longer meeting transcript. Extract the key points, decisions, and any action items mentioned in this segment only.

Return ONLY a valid JSON object with this schema:
{
  "key_points": ["<string>", ...],
  "action_items": [
    {
      "task": "<string>",
      "owner": "<string>",
      "deadline": "<string>",
      "confidence": "high" | "medium" | "low"
    }
  ]
}
```

### `SYNTHESIS_PROMPT`

Used after all chunks have been summarized, to produce the final unified output:

```
You are given summaries from multiple segments of the same meeting. Synthesize them into one unified meeting summary and one deduplicated list of action items.

If the same action item appears in multiple segments, keep only the most detailed version. Do not duplicate items.

Return ONLY a valid JSON object following this exact schema:
{
  "summary": "<string>",
  "action_items": [
    {
      "task": "<string>",
      "owner": "<string>",
      "deadline": "<string>",
      "confidence": "high" | "medium" | "low"
    }
  ]
}
```

### `FOLLOWUP_EMAIL_PROMPT`

```
You are a professional assistant. Draft a concise follow-up email to send to meeting attendees.

You will be given:
- A meeting summary
- A list of action items with owners and deadlines

The email must:
- Have a clear subject line starting with "[Meeting Follow-up]"
- Open with one sentence context on what the meeting was about
- List each action item as a bullet: owner — task — deadline
- Close with a professional sign-off

Return ONLY the raw email text. No JSON. No markdown. No explanation.
```

### `CONTEXT_AWARE_PROMPT`

Used when previous meeting data is available (recurring meeting memory):

```
You are an expert meeting analyst with memory of previous meetings.

You will be given:
1. The current meeting transcript
2. A list of action items that were open from the previous meeting

Your tasks:
- Identify which previous action items were resolved, discussed, or carried forward in this meeting
- Extract all new action items from the current meeting
- Flag any action items that have been carried over without resolution

Return ONLY a valid JSON object with this schema:
{
  "summary": "<string>",
  "resolved_items": ["<task string>", ...],
  "carried_over_items": ["<task string>", ...],
  "new_action_items": [
    {
      "task": "<string>",
      "owner": "<string>",
      "deadline": "<string>",
      "confidence": "high" | "medium" | "low"
    }
  ]
}
```

---

## OpenRouter API call specification

All LLM calls in `summarizer.py` and `action_extractor.py` must follow this exact pattern:

- **Base URL**: `https://openrouter.ai/api/v1/chat/completions`
- **Method**: POST
- **Headers**:
  - `Authorization: Bearer <openrouter_api_key from settings>`
  - `Content-Type: application/json`
  - `HTTP-Referer: http://localhost:8501` (required by OpenRouter for free tier)
  - `X-Title: MeetingSummarizer`
- **Body**:
  ```
  {
    "model": "<model from settings>",
    "messages": [
      {"role": "system", "content": "<prompt from prompt_templates>"},
      {"role": "user", "content": "<transcript or chunk text>"}
    ],
    "temperature": 0.2,
    "max_tokens": 2048
  }
  ```
- **Response path**: `response.json()["choices"][0]["message"]["content"]`
- **Retry logic**: if JSON parsing fails on first attempt, make exactly one retry with the same payload. If it fails again, raise a descriptive `RuntimeError`.

---

## Pydantic data models — complete field definitions

### `Meeting` dataclass (in `src/storage/models.py`)

```
@dataclass
class Meeting:
    title: str
    date: str                  # ISO format: "YYYY-MM-DD"
    transcript: str            # full cleaned transcript text
    summary: str               # generated summary string
    action_items: str          # JSON-serialized list of ActionItem dicts
    id: int = None             # set by SQLite on insert
    audio_path: str = None     # path to original audio file, None if text input
    created_at: str = None     # ISO datetime string, set on insert
```

### `ActionItem` dataclass (in `src/storage/models.py`)

```
@dataclass
class ActionItem:
    task: str
    owner: str
    deadline: str
    confidence: str            # "high", "medium", or "low"
```

### `RunResult` dataclass (in `src/storage/models.py`)

```
@dataclass
class RunResult:
    summary: str
    action_items: list[ActionItem]
    transcript: str
    meeting_id: int
    exports: dict[str, str]    # e.g. {"markdown": "data/outputs/...", "calendar": "..."}
```

---

## SQLite schema

The `meetings` table in `database.py` must be created with exactly this SQL:

```sql
CREATE TABLE IF NOT EXISTS meetings (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    date        TEXT NOT NULL,
    audio_path  TEXT,
    transcript  TEXT NOT NULL,
    summary     TEXT NOT NULL,
    action_items TEXT NOT NULL,
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);
```

---

## Chunker logic specification

In `src/analysis/chunker.py`:

- Estimate token count as `len(text.split()) * 1.3` (word count × 1.3 approximation)
- If the transcript fits within `max_tokens`, return it as a single-element list — do not chunk unnecessarily
- Split on double newlines (`\n\n`) first (paragraph boundaries)
- If a paragraph is itself too long, split on `. ` (sentence boundary), keeping the period
- Never split in the middle of a speaker turn — if the transcript has speaker labels (`SPEAKER_XX:`), treat each speaker turn as an atomic unit that must not be split
- Each chunk must have a minimum of 3 sentences to avoid feeding the LLM trivially small pieces

---

## Diarization + transcript merge logic

In `src/transcription/merger.py`:

The merge strategy is timestamp-based alignment:
1. Split the raw Whisper transcript into sentences
2. For each sentence, estimate its start timestamp based on its character position relative to total length and total audio duration
3. For each estimated timestamp, find the diarization segment whose time range contains it
4. Prepend that segment's speaker label to the sentence
5. Collapse consecutive sentences from the same speaker into one paragraph

If diarization segments are empty or unavailable, return the transcript unchanged with no speaker labels.

---

## Streamlit UI layout specification

`app/main.py` must implement exactly this layout:

```
st.set_page_config(title="Meeting Summarizer", layout="wide", page_icon="🎙️")

Header:
  st.title("🎙️ Meeting Summarizer & Action Item Extractor")
  st.caption("Upload a meeting recording or transcript to get a structured summary and action items.")

Left column (ratio 1):
  st.subheader("Upload")
  file_uploader — accepts mp3, wav, m4a, txt, vtt, srt
  
  st.subheader("Options")
  selectbox — Whisper model size: ["base", "small", "medium"]
  checkbox — Enable speaker diarization (note: slower)
  
  st.subheader("Export")
  checkbox — Save as Markdown
  checkbox — Send follow-up email
  checkbox — Export to calendar (.ics)
  
  if email checkbox checked:
    text_input — Recipient email address
  
  button — "Analyze Meeting" (primary)

Right column (ratio 2):
  if not yet analyzed:
    st.info("Upload a file and click Analyze to get started.")
  
  if analyzing:
    st.spinner("Processing your meeting...")
  
  if results ready:
    summary_card(result.summary)           # from components.py
    st.divider()
    action_items_table(result.action_items) # from components.py
    st.divider()
    export_status(result.exports)           # from components.py
    download_button for markdown file if markdown export was selected
```

---

## `tests/fixtures/` file contents

### `tests/fixtures/sample.txt`

Write exactly this content:

```
Alice: Good morning everyone. Let's get started with the sprint review.
Bob: Sure. I finished the authentication module last week. All tests are passing.
Alice: Great. We need to ship v2.0 by end of this sprint. Bob, can you write the release notes?
Bob: Yes, I'll have them ready by Thursday.
Carol: I still need to review the design mockups for the dashboard. I can do that by Wednesday.
Alice: Perfect. Also, someone needs to set up the staging environment before Friday.
Bob: I can do that too. I'll handle it by Thursday as well.
Carol: One more thing — we should schedule a demo for the client next week.
Alice: Good point. Carol, can you send the client a calendar invite for Monday at 10am?
Carol: Will do.
Alice: Alright, that covers everything. Thanks everyone.
```

### `tests/fixtures/sample.vtt`

Write exactly this content:

```
WEBVTT

00:00:01.000 --> 00:00:05.000
Alice: Good morning everyone. Let's get started with the sprint review.

00:00:06.000 --> 00:00:12.000
Bob: Sure. I finished the authentication module last week. All tests are passing.

00:00:13.000 --> 00:00:20.000
Alice: Great. We need to ship v2.0 by end of this sprint. Bob, can you write the release notes?

00:00:21.000 --> 00:00:25.000
Bob: Yes, I'll have them ready by Thursday.

00:00:26.000 --> 00:00:33.000
Carol: I still need to review the design mockups for the dashboard. I can do that by Wednesday.

00:00:34.000 --> 00:00:40.000
Alice: Perfect. Also, someone needs to set up the staging environment before Friday.

00:00:41.000 --> 00:00:47.000
Bob: I can do that too. I'll handle it by Thursday as well.

00:00:48.000 --> 00:00:54.000
Carol: One more thing — we should schedule a demo for the client next week.

00:00:55.000 --> 00:01:02.000
Alice: Good point. Carol, can you send the client a calendar invite for Monday at 10am?

00:01:03.000 --> 00:01:05.000
Carol: Will do.

00:01:06.000 --> 00:01:10.000
Alice: Alright, that covers everything. Thanks everyone.
```

---

## Error handling patterns

Apply these patterns consistently across all modules:

### API call failures (`summarizer.py`, `action_extractor.py`)
```
try:
    response = requests.post(...)
    response.raise_for_status()
except requests.exceptions.HTTPError as e:
    raise RuntimeError(f"OpenRouter API error {response.status_code}: {response.text}") from e
except requests.exceptions.ConnectionError:
    raise RuntimeError("Cannot reach OpenRouter API. Check your internet connection.")
```

### JSON parsing failures (`action_extractor.py`)
```
try:
    result = json.loads(raw_text)
except json.JSONDecodeError:
    # retry once
    # if second attempt also fails:
    raise RuntimeError(f"LLM returned invalid JSON after 2 attempts. Raw response: {raw_text[:300]}")
```

### File not found (`audio_loader.py`, `transcript_loader.py`)
```
if not Path(file_path).exists():
    raise FileNotFoundError(f"File not found: {file_path}")
```

### Diarization unavailable (`diarizer.py`)
```
# If pyannote import fails or HF token is missing, log a warning and return empty list
# Do NOT raise an exception — diarization is optional
```

---

## `config/.env.example` content

Write this file exactly:

```
# OpenRouter API key — get yours free at https://openrouter.ai
OPENROUTER_API_KEY=your_openrouter_api_key_here

# HuggingFace token — required for pyannote speaker diarization
# Get it free at https://huggingface.co/settings/tokens
# Also accept the model terms at https://huggingface.co/pyannote/speaker-diarization-3.1
HF_TOKEN=your_huggingface_token_here

# Whisper model size: base (fastest), small, medium, large (most accurate)
WHISPER_MODEL=base

# SQLite database path (relative to project root)
DB_PATH=data/meetings.db

# Gmail SMTP credentials for email export
# Use an App Password, not your real Gmail password
# Generate one at https://myaccount.google.com/apppasswords
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=your_gmail_app_password_here

# Notion integration (optional)
# Get your integration token at https://www.notion.so/my-integrations
NOTION_API_KEY=your_notion_integration_token_here
NOTION_DATABASE_ID=your_notion_database_id_here
```

---

## `requirements.txt` content

Write this file exactly:

```
openai-whisper
pyannote.audio
torch
torchaudio
requests
pydantic-settings
python-dotenv
streamlit
icalendar
pytest
pytest-mock
ruff
```

---

## `Makefile` content

Write this file exactly:

```makefile
.PHONY: install run test lint clean

install:
	pip install -r requirements.txt

run:
	streamlit run app/main.py

test:
	pytest tests/ -v

lint:
	ruff check src/ app/

clean:
	rm -f data/uploads/*
	rm -f data/outputs/*
```

---

## `.gitignore` content

Write this file exactly:

```
.env
data/uploads/
data/outputs/
data/meetings.db
__pycache__/
*.pyc
*.pyo
.pytest_cache/
.ruff_cache/
.DS_Store
*.egg-info/
dist/
build/
```

---

## Generation order

Generate files in this order to avoid import errors when reviewing:

1. `config/settings.py`
2. `config/.env.example`
3. `src/storage/models.py`
4. `src/storage/database.py`
5. `src/storage/meeting_repo.py`
6. `src/ingestion/validator.py`
7. `src/ingestion/audio_loader.py`
8. `src/ingestion/transcript_loader.py`
9. `src/transcription/whisper_transcriber.py`
10. `src/transcription/diarizer.py`
11. `src/transcription/merger.py`
12. `src/analysis/prompt_templates.py`
13. `src/analysis/chunker.py`
14. `src/analysis/summarizer.py`
15. `src/analysis/action_extractor.py`
16. `src/export/markdown_exporter.py`
17. `src/export/email_sender.py`
18. `src/export/calendar_exporter.py`
19. `src/export/notion_exporter.py`
20. `src/pipeline/runner.py`
21. `app/components.py`
22. `app/main.py`
23. `tests/fixtures/sample.txt`
24. `tests/fixtures/sample.vtt`
25. `tests/test_transcription.py`
26. `tests/test_analysis.py`
27. `tests/test_pipeline.py`
28. `requirements.txt`
29. `Makefile`
30. `.gitignore`
31. `README.md`

Every `__init__.py` file should be empty (just a comment `# module init`).

After generating all files, print a summary table listing every file and its status (generated / skipped). Do not skip any file.
