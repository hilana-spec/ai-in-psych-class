# Local Research Notes App

Local-first FastAPI + SQLite app for writing, organizing, and querying research notes with optional Google Gemini support.

## Features

- Structured notes for journal articles and research design
- Project and tag organization
- SQLite full-text search over note content and attached article text
- AI-assisted note analysis with tag suggestions and summaries
- Grounded Q&A over saved notes
- Article upload for AI-generated draft notes from PDF or text files

## Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
```

Set `GOOGLE_API_KEY` in `.env` to enable AI actions.

## Run

```bash
.venv/bin/uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000`.

## Test

```bash
.venv/bin/pytest
```
