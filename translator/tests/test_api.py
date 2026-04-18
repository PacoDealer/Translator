"""
API tests — mock Ollama and graph so tests run without a live model.
Run: pytest tests/test_api.py -v
"""
from contextlib import contextmanager
from unittest.mock import AsyncMock, MagicMock, patch

import httpx

NOVEL_ID = "testnovel"
SAMPLE_JOB = {
    "source_text": "他站在山顶，望着远方的城市，心中充满了复仇的火焰。",
    "source_lang": "zh",
    "novel_id": NOVEL_ID,
    "chapter_number": 1,
}


@contextmanager
def _patch_ollama(mock_get):
    with patch("backend.api.httpx.AsyncClient") as MockClient:
        MockClient.return_value.__aenter__ = AsyncMock(return_value=MagicMock(get=mock_get))
        MockClient.return_value.__aexit__ = AsyncMock(return_value=False)
        yield MockClient


def test_health_ok(client):
    async def mock_get(*args, **kwargs):
        return MagicMock(status_code=200)
    with _patch_ollama(mock_get):
        r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "ollama": True}


def test_health_degraded(client):
    async def mock_get(*args, **kwargs):
        raise httpx.ConnectError("refused")
    with _patch_ollama(mock_get):
        r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "degraded", "ollama": False}


def test_translate_returns_result(client):
    mock_graph = MagicMock()
    mock_graph.invoke.return_value = {
        "draft": "He stood at the mountain's peak, his heart ablaze with vengeance.",
        "quality_score": 90,
        "new_terms": [],
    }
    with patch("backend.api._get_graph", return_value=mock_graph):
        r = client.post("/translate", json=SAMPLE_JOB)
    assert r.status_code == 200
    data = r.json()
    assert data["english_text"] == "He stood at the mountain's peak, his heart ablaze with vengeance."
    assert data["quality_score"] == 90
    assert data["glossary_updates"] == []


def test_glossary_put_and_get(client, glossary_db):
    term = {"original": "단전", "translation": "Dantian", "context_note": "energy center", "locked": True}
    r = client.put(f"/glossary/{NOVEL_ID}/term", json=term)
    assert r.status_code == 200
    assert r.json() == {"ok": True}
    r = client.get(f"/glossary/{NOVEL_ID}")
    assert r.status_code == 200
    terms = r.json()["terms"]
    assert len(terms) == 1
    assert terms[0]["original"] == "단전"
    assert terms[0]["translation"] == "Dantian"
    assert terms[0]["locked"] is True


def test_glossary_empty(client, glossary_db):
    r = client.get("/glossary/unknown_novel")
    assert r.status_code == 200
    assert r.json() == {"terms": []}
