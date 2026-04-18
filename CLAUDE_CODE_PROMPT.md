# Claude Code — Project Init Prompt
*Paste this verbatim to start a new Claude Code session for the translator backend.*

---

## Context

I am building a literary-quality novel translation engine called "translator". It translates Chinese, Korean, and Japanese web novels into English — NOT flat MTL (Machine Translation Literal) output, but genuine literary prose that preserves tone, honorifics, cultural nuance, and genre-specific terminology (Wuxia, Xianxia, Murim, Isekai).

The system must be:
- 100% free (uses Ollama with Qwen3:8b locally — no paid APIs)
- Cross-platform (macOS, Linux, Windows)
- Usable as a CLI tool and as a REST API (for future iOS integration)

The full research, architecture decisions, and key learnings are in:
- `RESEARCH.md` — model choices, datasets, pipeline research
- `LEARNINGS.md` — non-obvious insights that save days of work
- `ARCHITECTURE.md` — full technical design document

Read all three files before writing any code.

---

## What to Build

Initialize a Python project at `translator/` with the following structure:

```
translator/
├── backend/
│   ├── __init__.py
│   ├── api.py
│   ├── graph.py
│   ├── models.py
│   ├── glossary.py
│   ├── memory.py
│   └── agents/
│       ├── __init__.py
│       ├── cultural_analyst.py
│       ├── glossary_enforcer.py
│       ├── prose_architect.py
│       └── qa_editor.py
├── cli/
│   └── translate.py
├── data/               (auto-created at runtime)
├── docker/
│   └── docker-compose.yml
├── tests/
│   └── test_pipeline.py
├── Dockerfile
└── requirements.txt
```

---

## Step-by-Step Tasks

### 1. `requirements.txt`
Include: `langgraph`, `langchain`, `langchain-ollama`, `langchain-core`, `fastapi`, `uvicorn[standard]`, `chromadb`, `pydantic>=2`, `sqlite-utils`, `typer`, `httpx`

### 2. `backend/models.py`
Pydantic v2 models:
- `GlossaryTerm(original, translation, context_note="", locked=False)`
- `CulturalMetadata(speaker_hierarchy, tone, register, murim_terms=[], ambiguous_pronouns=[])`
- `TranslationJob(source_text, source_lang, chapter_number=1, novel_id="default")`
- `TranslationResult(english_text, quality_score, glossary_updates=[])`

### 3. `backend/glossary.py`
SQLite-backed store using `sqlite-utils`. Functions:
- `add_term(novel_id, GlossaryTerm)`
- `get_all(novel_id) -> list[GlossaryTerm]`
- `format_for_prompt(novel_id) -> str`
DB file: `data/glossary.db` (auto-created)

### 4. `backend/memory.py`
ChromaDB persistent store at `data/chroma/`. Functions:
- `add_chapter_summary(novel_id, chapter, summary)`
- `get_recent_context(novel_id, chapter, n=3) -> str`

### 5. `backend/agents/cultural_analyst.py`
Uses `ChatOllama`. System prompt instructs the model to output ONLY a JSON object analyzing: speaker_hierarchy, tone, register, murim_terms, ambiguous_pronouns. Returns `CulturalMetadata`.

### 6. `backend/agents/glossary_enforcer.py`
Queries existing glossary. For each new term in `metadata.murim_terms`, asks Ollama for a translation and adds it (unlocked) to the DB. Returns `(glossary_string, new_terms_list)`.

### 7. `backend/agents/prose_architect.py`
Uses `ChatOllama` with temperature=0.3. System prompt: "You are a fantasy novelist — write like Brandon Sanderson or Will Wight. Dynamic Equivalence: preserve feeling over literal meaning. Use all glossary terms exactly. Preserve every sentence." Returns draft English string.

### 8. `backend/agents/qa_editor.py`
Uses `ChatOllama`. Checks for dropped sentences, flat prose, inconsistent terms. Returns `(score: int, critique: str)` from a JSON response.

### 9. `backend/graph.py`
`StateGraph` with nodes: analyst → glossary → prose → editor.
Conditional edge from editor: if score < 85 AND iterations < 3, loop to prose. Otherwise END.
State includes: job, model, metadata, glossary, new_terms, draft, quality_score, critique, iterations.

### 10. `backend/api.py`
FastAPI app. Routes: `GET /health`, `POST /translate`, `GET /glossary/{novel_id}`, `PUT /glossary/{novel_id}/term`.

### 11. `cli/translate.py`
Typer CLI. Usage: `python cli/translate.py input.txt --lang zh --novel-id mynovel --chapter 1 --model qwen3:8b`
Writes output to `input_translated.txt`. Prints quality score and new term count.

### 12. `docker/docker-compose.yml`
Two services: `ollama` (ollama/ollama:latest, port 11434, persistent volume) and `translator` (built from Dockerfile, port 8000, depends on ollama health check, mounts `./data`).

### 13. `Dockerfile`
`python:3.12-slim`, installs requirements, runs `uvicorn backend.api:app --host 0.0.0.0 --port 8000`.

### 14. `tests/test_pipeline.py`
Basic smoke test: mock Ollama responses, run full graph with a short Chinese test string, assert `quality_score` is an int and `english_text` is non-empty.

---

## Key Constraints
- All agent prompts must instruct the model to output structured content (JSON where specified)
- Glossary is scoped per `novel_id` — different novels never share terms
- The QA loop must cap at 3 iterations to prevent infinite loops
- The `data/` directory must be gitignored (contains user's novel data and glossary)
- No hardcoded API keys anywhere — model name is always a parameter
