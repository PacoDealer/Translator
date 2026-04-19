# Translator — Claude Code Context

## What this is
Literary-quality novel translation engine for Chinese, Korean, and Japanese web novels → English.
NOT flat MTL — preserves tone, honorifics, cultural nuance, genre terminology (Wuxia, Xianxia, Murim, Isekai).
100% free: uses Ollama + local models (no paid APIs). Cross-platform CLI + REST API.

## Project path
`/Users/martingamberg/Projects/Translator`

## Key docs — read at session start
- `ARCHITECTURE.md` — full technical design, pipeline diagram, data models, API endpoints
- `RESEARCH.md` — model choices, dataset decisions, pipeline research
- `LEARNINGS.md` — non-obvious insights that save days of work

## Session close — mandatory every session
1. Update `CLAUDE.md` current state (Done/Pending sections)
2. Update `ARCHITECTURE.md` if any structural changes
3. Update `LEARNINGS.md` with any non-obvious discoveries
4. Commit all changes: `git add -A && git commit -m "..."`
5. Push: `git push`
No exceptions — every session ends with a push.

## Architecture (4-agent LangGraph pipeline)
```
Cultural Analyst → Glossary Enforcer → Prose Architect ⇄ QA Editor (loop ≤3x if score < 85)
```
Code lives in `translator/backend/agents/`. Pipeline wired in `translator/backend/graph.py`.

## Tech stack
- Python 3.11 (venv at `translator/.venv`) — system Python is 3.9/Xcode, avoid it
- FastAPI + LangGraph + LangChain
- NiceGUI 3.x — browser UI at http://localhost:8080
- Ollama (local): `qwen3:8b` default, `qwen3:4b` fallback
- SQLite (glossary) + ChromaDB (chapter memory)
- Typer CLI + Docker Compose

## Running locally
```bash
cd translator/
source .venv/bin/activate

# UI (preferred — full 5-zone browser interface)
python ui/app.py                          # opens http://localhost:8080

# API only (for iOS / curl testing)
uvicorn backend.api:app --reload

# CLI
python cli/translate.py input.txt --lang ko --novel-id mynovel

# Tests (always use python -m pytest, not bare pytest)
python -m pytest tests/ -v
```

## API endpoints
```
GET  /health
POST /translate          body: TranslationJob
GET  /glossary/{novel_id}
PUT  /glossary/{novel_id}/term
```

## Key file paths
```
translator/ui/app.py              NiceGUI UI — 5-zone CAT layout, calls LangGraph directly
translator/backend/graph.py       LangGraph StateGraph — use .stream() not .invoke() for UI
translator/backend/api.py         FastAPI — kept for iOS/CLI use
translator/backend/glossary.py    SQLite glossary — get_all(), add_term(), format_for_prompt()
translator/backend/chapters.py    SQLite chapters — save_chapter(), get_chapters(), delete_chapter(), next_chapter_number()
translator/backend/models.py      Pydantic models — TranslationJob, TranslationResult, GlossaryTerm
translator/tests/conftest.py      pytest fixtures — client (TestClient), glossary_db (tmp SQLite)
translator/tests/test_api.py      FastAPI endpoint tests (5 tests, all mocked)
translator/tests/test_pipeline.py LangGraph pipeline smoke test (1 test, mocked)
```

## Key constraints — never violate
- Glossary is scoped per `novel_id` — novels never share terms
- QA loop caps at 3 iterations — no infinite loops
- `data/` is gitignored — contains user novel data and glossary DBs
- No hardcoded API keys — model name is always a parameter
- Temperature: 0.0 for Analyst/Enforcer/QA; 0.3 for Prose Architect only

## GitHub repo
https://github.com/PacoDealer/Translator  ← push here every session

## Current state (post session 4 — 2026-04-19)

**Done:**
- Full 4-agent LangGraph pipeline (Cultural Analyst → Glossary Enforcer → Prose Architect ⇄ QA Editor)
- FastAPI REST server with `/health`, `/translate`, `/glossary` endpoints
- NiceGUI browser UI (`ui/app.py`) — 5-zone CAT layout, live agent progress, clickable chapter history
- Chapter persistence (SQLite via `backend/chapters.py`) — history survives restarts, auto-loaded per novel_id
- Glossary manager at `/glossary` — full CRUD (add/delete/lock-toggle), filter, export/import JSON
- Cloud deployment infrastructure:
  - `backend/agents/_llm.py` — `get_llm()` factory reads `OLLAMA_BASE_URL` env var
  - `deploy.sh` — one-command Cloud Run deploy with Cloud Storage SQLite mount
  - `firebase.json` — Firebase Hosting rewrite to Cloud Run
  - `translator/.env.example` — all env vars documented
  - Dockerfile updated: runs `ui/app.py`, PORT from env, headless-safe
- 6 tests passing — pipeline test now uses `glossary_db` fixture (isolated from real DB)
- Python 3.11 venv at `translator/.venv`

**Pending:**
- Ollama must be running for real translations (`ollama pull qwen3:8b && ollama serve`)
- Cloud Run deploy not yet executed — user needs to: enable Cloud Run API, install cloudflared, run `./deploy.sh <tunnel-url>`
- iOS/Yomi integration — after Yomi is complete

## Future integrations
- iOS (Yomi): hook into `TextReaderView.swift:267` `loadContent()` — POST to `http://localhost:8000/translate` via URLSession + SSE streaming
- Server discovery: `python-zeroconf` on Mac + `NWBrowser` on iOS, or QR code at startup
- Desktop distribution: Tauri wrapping the NiceGUI UI with Python sidecar (~15MB .dmg)
- Manga OCR pipeline: VNRecognizeTextRequest → bubble detection → inpainting → same 4-agent translation
