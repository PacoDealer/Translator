# Architecture: Translator Engine
*Technical design — 100% free, cross-platform (macOS / Linux / Windows)*

---

## Overview

```
User
  │
  ├─ CLI: python cli/translate.py chapter.txt --lang ko
  │
  └─ API: POST http://localhost:8000/translate
              │
              ▼
        LangGraph Pipeline
        ┌─────────────────────────────────────────┐
        │                                         │
        │  [1] Cultural Analyst                   │
        │      • Input: raw source text           │
        │      • Output: CulturalMetadata JSON    │
        │           (hierarchy, tone, terms)      │
        │                  │                      │
        │  [2] Glossary Enforcer                  │
        │      • Queries: SQLite glossary DB      │
        │      • Adds new terms (pending approval)│
        │      • Output: glossary constraints     │
        │                  │                      │
        │  [3] Prose Architect                    │
        │      • Input: text + metadata + glossary│
        │      • Style: Brandon Sanderson / Will  │
        │        Wight — punchy, immersive        │
        │      • Output: draft English text       │
        │                  │                      │
        │  [4] QA Editor ──┘                      │
        │      • Scores: 0–100                    │
        │      • if score < 85 AND iter < 3:      │
        │        → loops back to [3] with notes   │
        │      • else: done                       │
        └─────────────────────────────────────────┘
              │
              ▼
        TranslationResult
        { english_text, quality_score, glossary_updates }
```

---

## Project Structure

```
translator/
├── backend/
│   ├── __init__.py
│   ├── api.py              FastAPI REST server
│   ├── graph.py            LangGraph StateGraph definition
│   ├── models.py           Pydantic data models
│   ├── glossary.py         SQLite-backed term store
│   ├── memory.py           ChromaDB chapter summaries
│   └── agents/
│       ├── __init__.py
│       ├── cultural_analyst.py
│       ├── glossary_enforcer.py
│       ├── prose_architect.py
│       └── qa_editor.py
├── ui/
│   └── app.py              NiceGUI browser UI (5-zone CAT layout)
├── cli/
│   └── translate.py        CLI entry point (Typer)
├── data/
│   ├── glossary.db         SQLite (auto-created)
│   └── chroma/             ChromaDB store (auto-created)
├── docker/
│   └── docker-compose.yml  Ollama + backend in one command
├── Dockerfile
├── requirements.txt
└── tests/
    ├── conftest.py          Shared pytest fixtures (client, glossary_db)
    ├── test_pipeline.py     LangGraph pipeline smoke tests (mocked)
    └── test_api.py          FastAPI endpoint tests (mocked)
```

---

## Data Models

```python
GlossaryTerm:
  original: str          # "단전"
  translation: str       # "Dantian"
  context_note: str      # "used only by elders"
  locked: bool           # if True, never overwrite

CulturalMetadata:
  speaker_hierarchy: str # "Master speaking to disciple"
  tone: str              # "archaic/formal/threatening"
  register: str          # "formal" | "casual" | "archaic" | "mixed"
  murim_terms: [str]     # ["단전", "내공", "무림"]
  ambiguous_pronouns: [str]  # ["he/she in line 3"]

TranslationJob:
  source_text: str
  source_lang: str       # "zh" | "ko" | "ja"
  chapter_number: int
  novel_id: str          # namespaces glossary + memory

TranslationResult:
  english_text: str
  quality_score: int     # 0–100
  glossary_updates: [GlossaryTerm]
```

---

## LLM Layer

| Component | Value |
|---|---|
| Runtime | Ollama (local, free, cross-platform) |
| Default model | `qwen3:8b` (~5 GB) |
| Fallback model | `qwen3:4b` (~2.5 GB) |
| API format | OpenAI-compatible (`/v1/chat/completions`) |
| Temperature | 0.0 for Analyst/Enforcer/QA; 0.3 for Prose |

Swap model with `--model deepseek-r1:8b` — zero code changes.

---

## Glossary Store (SQLite)

Table: `terms`
```
novel_id | original | translation | context_note | locked
```
- Scoped per novel (`novel_id`)
- `locked=1` terms are never overwritten by the Enforcer
- Exported as JSON for manual editing or iOS injection

---

## Memory Store (ChromaDB)

- Collection per `novel_id`
- Each document = 1,000-word summary of a chapter
- Queried at start of Prose Architect step
- Returns top-3 most relevant prior chapter summaries
- Prevents "who is this character again?" hallucinations

---

## API Endpoints

```
GET  /health                          Ollama connectivity check
POST /translate                       Run full pipeline
     Body: TranslationJob
     Query: ?model=qwen3:8b
GET  /glossary/{novel_id}             Get all terms
PUT  /glossary/{novel_id}/term        Add or lock a term
```

---

## UI (NiceGUI — browser-based)

5-zone CAT (Computer-Assisted Translation) layout running at `http://localhost:8080`:

| Zone | Contents |
|---|---|
| Header | Novel ID, Language selector (ko/zh/ja), Model selector |
| Left | Session history — chapter # + quality score badge per chapter |
| Center | Source textarea → Translation textarea (read-only) → Translate button |
| Right | Glossary table (Source → English, lock icon) + Add Term form |
| Bottom | Agent progress: `○ Cultural Analyst → ○ Glossary → ○ Prose Architect → ○ QA Editor` |

**How it works:** NiceGUI calls LangGraph directly (same process, no HTTP). Uses `graph.stream(stream_mode="updates")` — each node completion is pushed to the UI immediately. Progress icons cycle pending → running → done as agents complete. Glossary reads/writes go direct to SQLite via `glossary.py`.

**Run:**
```bash
cd translator/
source .venv/bin/activate
python ui/app.py
# Opens http://localhost:8080
```

---

## Deployment

**Local (development):**
```bash
ollama pull qwen3:8b
pip install -r requirements.txt
uvicorn backend.api:app --reload   # API only
# or
python ui/app.py                   # Full UI (preferred)
```

**Docker (any OS):**
```bash
docker compose -f docker/docker-compose.yml up
# Ollama + FastAPI start together; model pulled automatically
```

---

## Testing

```bash
cd translator/
source .venv/bin/activate
python -m pytest tests/ -v   # 6 tests, all mocked (no Ollama needed)
```

| File | Coverage |
|---|---|
| `tests/conftest.py` | `client` fixture (TestClient with lifespan), `glossary_db` fixture (tmp SQLite) |
| `tests/test_pipeline.py` | Full LangGraph pipeline with mocked ChatOllama |
| `tests/test_api.py` | `/health` (ok + degraded), `POST /translate`, `GET/PUT /glossary` |

**Important:** Always run with `python -m pytest`, not bare `pytest` — the venv uses Python 3.11 but macOS system Python is 3.9 (from Xcode) and `pytest` on PATH may resolve to the wrong interpreter.

---

## Future: iOS Integration

When the iOS reader is ready:
1. User runs `python ui/app.py` on their Mac (or `docker compose up`)
2. iOS app (Yomi) calls `POST http://localhost:8000/translate` via URLSession
3. Hook point in Yomi: `TextReaderView.swift:267` — `loadContent()` after `bridge.parseChapter()`
4. Use SSE (`StreamingResponse`) for token streaming; Bonjour/mDNS or QR code for server discovery
5. No Swift changes to the translation logic — it's all in Python

## Future: Manga Pipeline

Add before the translation step:
1. `VNRecognizeTextRequest` (iOS) or manga-ocr ONNX (server) for OCR
2. RT-DETR-v2 for text bubble detection
3. LaMa for inpainting (remove original text from image)
4. Same 4-agent pipeline for the extracted text
5. SwiftUI typesetting renderer to place translated text back
