from fastapi import FastAPI
from .graph import build_graph
from .glossary import get_all, add_term
from .models import TranslationJob, TranslationResult, GlossaryTerm
import httpx
import os

app = FastAPI(title="Translator API", version="0.1.0")
_graph = None

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")


def _get_graph():
    global _graph
    if _graph is None:
        _graph = build_graph()
    return _graph


@app.get("/health")
async def health():
    try:
        async with httpx.AsyncClient() as client:
            r = await client.get(f"{OLLAMA_HOST}/api/tags", timeout=3)
        return {"status": "ok", "ollama": r.status_code == 200}
    except Exception:
        return {"status": "degraded", "ollama": False}


@app.post("/translate", response_model=TranslationResult)
async def translate_chapter(job: TranslationJob, model: str = "qwen3:8b"):
    result = _get_graph().invoke({"job": job, "model": model, "iterations": 0})
    return TranslationResult(
        english_text=result["draft"],
        quality_score=result["quality_score"],
        glossary_updates=result.get("new_terms", []),
    )


@app.get("/glossary/{novel_id}")
async def get_glossary(novel_id: str):
    return {"terms": [t.model_dump() for t in get_all(novel_id)]}


@app.put("/glossary/{novel_id}/term")
async def put_term(novel_id: str, term: GlossaryTerm):
    add_term(novel_id, term)
    return {"ok": True}
