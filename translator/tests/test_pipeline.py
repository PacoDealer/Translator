"""
Smoke tests — mock Ollama so tests run without a live model.
Run: pytest tests/
"""
import json
from unittest.mock import patch, MagicMock
from backend.graph import build_graph
from backend.models import TranslationJob

SAMPLE_ZH = "他站在山顶，望着远方的城市，心中充满了复仇的火焰。"

_METADATA = {
    "speaker_hierarchy": "Protagonist alone, internal monologue",
    "tone": "brooding/determined",
    "register": "formal",
    "murim_terms": ["内功"],
    "ambiguous_pronouns": [],
}
_QA_PASS = {"score": 90, "critique": "None"}


def _mock_ollama(content: str):
    m = MagicMock()
    m.content = content
    return m


def test_full_pipeline_runs():
    with (
        patch("backend.agents.cultural_analyst.ChatOllama") as MockA,
        patch("backend.agents.glossary_enforcer.ChatOllama") as MockG,
        patch("backend.agents.prose_architect.ChatOllama") as MockP,
        patch("backend.agents.qa_editor.ChatOllama") as MockQ,
    ):
        MockA.return_value.invoke.return_value = _mock_ollama(json.dumps(_METADATA))
        MockG.return_value.invoke.return_value = _mock_ollama("Internal Energy")
        MockP.return_value.invoke.return_value = _mock_ollama(
            "He stood at the mountain's peak, gazing at the distant city, his heart ablaze with the fire of vengeance."
        )
        MockQ.return_value.invoke.return_value = _mock_ollama(json.dumps(_QA_PASS))

        graph = build_graph()
        result = graph.invoke({
            "job": TranslationJob(source_text=SAMPLE_ZH, source_lang="zh", novel_id="test", chapter_number=1),
            "model": "qwen3:8b",
            "iterations": 0,
        })

    assert isinstance(result["quality_score"], int)
    assert len(result["draft"]) > 0
    assert result["quality_score"] == 90
