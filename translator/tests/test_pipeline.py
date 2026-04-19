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


def test_full_pipeline_runs(glossary_db):
    with patch("backend.agents._llm.ChatOllama") as MockLLM:
        # Each agent calls ChatOllama() → returns an instance → .invoke() returns a response.
        # side_effect cycles through responses in call order: analyst, enforcer term, prose, qa.
        MockLLM.return_value.invoke.side_effect = [
            _mock_ollama(json.dumps(_METADATA)),           # cultural_analyst
            _mock_ollama("Internal Energy"),                # glossary_enforcer (1 term)
            _mock_ollama(                                   # prose_architect
                "He stood at the mountain's peak, gazing at the distant city, "
                "his heart ablaze with the fire of vengeance."
            ),
            _mock_ollama(json.dumps(_QA_PASS)),            # qa_editor
        ]

        graph = build_graph()
        result = graph.invoke({
            "job": TranslationJob(source_text=SAMPLE_ZH, source_lang="zh", novel_id="test", chapter_number=1),
            "model": "qwen3:8b",
            "iterations": 0,
        })

    assert isinstance(result["quality_score"], int)
    assert len(result["draft"]) > 0
    assert result["quality_score"] == 90
