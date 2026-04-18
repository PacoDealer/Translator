from typing import TypedDict
from langgraph.graph import StateGraph, END

from .agents.cultural_analyst import analyze
from .agents.glossary_enforcer import enforce
from .agents.prose_architect import translate
from .agents.qa_editor import review
from .memory import get_recent_context
from .models import TranslationJob, CulturalMetadata, GlossaryTerm

MAX_ITERATIONS = 3
QUALITY_THRESHOLD = 85


class TranslationState(TypedDict):
    job: TranslationJob
    model: str
    metadata: CulturalMetadata
    glossary: str
    new_terms: list[GlossaryTerm]
    draft: str
    quality_score: int
    critique: str
    iterations: int


def _analyst(state: TranslationState) -> dict:
    return {"metadata": analyze(state["job"].source_text, state["model"])}


def _glossary(state: TranslationState) -> dict:
    glossary, new_terms = enforce(state["job"].novel_id, state["metadata"], state["model"])
    return {"glossary": glossary, "new_terms": new_terms}


def _prose(state: TranslationState) -> dict:
    job = state["job"]
    prior = get_recent_context(job.novel_id, job.chapter_number)
    source = job.source_text
    if prior != "No prior chapters.":
        source = f"[Context from prior chapters]\n{prior}\n\n[Current chapter]\n{source}"
    draft = translate(source, state["metadata"], state["glossary"], state.get("critique", ""), state["model"])
    return {"draft": draft, "iterations": state.get("iterations", 0) + 1}


def _editor(state: TranslationState) -> dict:
    score, critique = review(state["job"].source_text, state["draft"], state["model"])
    return {"quality_score": score, "critique": critique}


def _should_revise(state: TranslationState) -> str:
    if state["quality_score"] < QUALITY_THRESHOLD and state.get("iterations", 0) < MAX_ITERATIONS:
        return "revise"
    return "done"


def build_graph():
    g = StateGraph(TranslationState)
    g.add_node("analyst", _analyst)
    g.add_node("glossary", _glossary)
    g.add_node("prose", _prose)
    g.add_node("editor", _editor)

    g.set_entry_point("analyst")
    g.add_edge("analyst", "glossary")
    g.add_edge("glossary", "prose")
    g.add_edge("prose", "editor")
    g.add_conditional_edges("editor", _should_revise, {"revise": "prose", "done": END})

    return g.compile()
