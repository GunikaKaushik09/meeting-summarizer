# Meeting Summarizer

Transcribes meeting audio and generates action-oriented summaries: a transcript,
a plain-language summary, key decisions, and action items with owners/deadlines
where mentioned.

## Architecture

```
meeting-summarizer/
├── backend/
│   ├── app/
│   │   ├── main.py           # FastAPI app entrypoint
│   │   ├── config.py         # settings loaded from .env
│   │   ├── database.py       # SQLAlchemy engine/session
│   │   ├── models.py         # Meeting DB model
│   │   ├── schemas.py        # Pydantic response schemas
│   │   ├── asr.py            # transcription (local Whisper or OpenAI API)
│   │   ├── summarizer.py     # LLM summarization (Claude, JSON output)
│   │   ├── pipeline.py       # background job: transcribe -> summarize
│   │   └── routers/
│   │       └── meetings.py   # upload / get / list endpoints
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   └── index.html            # single-page upload UI, no build step
└── README.md
```

**Flow:** upload audio → stored on disk + a `Meeting` row created (`status=uploaded`)
→ background task transcribes it (`status=transcribing`) → transcript is sent to
the LLM for summarization (`status=summarizing`) → result saved (`status=done`).
The frontend polls `GET /meetings/{id}` until it reaches `done` or `failed`.

## Tech choices & why

- **ASR:** two interchangeable providers behind one function
  (`backend/app/asr.py`):
  - `local` (default) — [faster-whisper](https://github.com/SYSTRAN/faster-whisper),
    runs on-device, no API key, no per-minute cost. Good for grading/demo.
  - `openai` — OpenAI's hosted Whisper API, swap in via `.env` for
    higher throughput without local compute.
- **LLM summarization:** two interchangeable providers behind one function
  (`backend/app/summarizer.py`), both prompted to return strict JSON
  (`summary`, `key_decisions`, `action_items`) so the backend can parse it
  directly without brittle regex:
  - `anthropic` — Claude, via the Anthropic API.
  - `gemini` (default in `.env.example`) — Google Gemini, which has a
    genuinely free tier (rate-limited, no credit card required). Get a key at
    [aistudio.google.com/apikey](https://aistudio.google.com/apikey).
- **Storage:** SQLite via SQLAlchemy — zero setup, swappable for Postgres by
  changing `DATABASE_URL`.
- **Frontend:** plain HTML/CSS/JS, no framework or build step — keeps the repo
  free of `node_modules` per submission requirements, while still giving a
  working upload → poll → view flow.

## Setup

### 1. Backend

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# edit .env: set GEMINI_API_KEY (free, no card needed — get one at
# https://aistudio.google.com/apikey) or switch LLM_PROVIDER=anthropic and
# set ANTHROPIC_API_KEY instead.
# ASR_PROVIDER=local works out of the box with no key;
# set ASR_PROVIDER=openai + OPENAI_API_KEY to use the Whisper API instead.

uvicorn app.main:app --reload --port 8000
```

API docs (Swagger UI) available at `http://localhost:8000/docs` once running.

### 2. Frontend

No build step — just open the file, or serve it statically:

```bash
cd frontend
python3 -m http.server 5500
# visit http://localhost:5500
```

Set the "API base URL" field in the page to `http://localhost:8000` (default).

## API

| Method | Endpoint              | Description                              |
|--------|------------------------|------------------------------------------|
| POST   | `/meetings/upload`     | Upload an audio file, starts processing  |
| GET    | `/meetings`            | List all meetings (id, filename, status) |
| GET    | `/meetings/{id}`       | Full detail: transcript, summary, items  |
| GET    | `/health`              | Health check                             |

Supported audio formats: `.mp3 .wav .m4a .mp4 .webm .ogg .flac`

## LLM prompt used for summarization

> "Summarize this meeting transcript into key decisions and action items."

Extended with a JSON schema instruction so the response is parsed reliably
(see `backend/app/summarizer.py` for the full prompt).

## Evaluation notes

- **Transcription accuracy:** local mode uses Whisper `base` by default; bump
  to `small`/`medium` in `asr.py` for better accuracy at the cost of speed.
- **Summary quality / prompt effectiveness:** the prompt explicitly forbids
  inventing information not present in the transcript, and returns empty
  lists rather than guessing when no decisions/action items are present.
- **Code structure:** clear separation between ASR, LLM, persistence, and API
  layers so each piece (e.g. swapping ASR providers) can change independently.

## Submission checklist (per assignment guidelines)

- [x] App runs without errors (`uvicorn` + static frontend, tested with
      FastAPI's TestClient during development)
- [x] No `node_modules`, `.env`, build artifacts, or editor folders committed
      (see `.gitignore`)
- [x] Only dependencies strictly required are listed in `requirements.txt`
- [x] Branch: `main`
- [x] Repo intended to be public / open-source

## Demo video

_Add a link here once recorded, per the deliverables list._
