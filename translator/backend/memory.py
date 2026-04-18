from pathlib import Path
import chromadb

_client: chromadb.ClientAPI | None = None


def _get_client() -> chromadb.ClientAPI:
    global _client
    if _client is None:
        Path("data/chroma").mkdir(parents=True, exist_ok=True)
        _client = chromadb.PersistentClient(path="data/chroma")
    return _client


def add_chapter_summary(novel_id: str, chapter: int, summary: str) -> None:
    col = _get_client().get_or_create_collection(novel_id)
    col.upsert(documents=[summary], ids=[f"ch_{chapter}"])


def get_recent_context(novel_id: str, chapter: int, n: int = 3) -> str:
    col = _get_client().get_or_create_collection(novel_id)
    if col.count() == 0:
        return "No prior chapters."
    results = col.query(query_texts=[f"chapter {chapter}"], n_results=min(n, col.count()))
    return "\n\n".join(results["documents"][0])
