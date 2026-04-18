from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage
from ..glossary import get_all, add_term, format_for_prompt
from ..models import CulturalMetadata, GlossaryTerm


def enforce(novel_id: str, metadata: CulturalMetadata, model: str = "qwen3:8b") -> tuple[str, list[GlossaryTerm]]:
    existing = {t.original for t in get_all(novel_id)}
    new_terms: list[GlossaryTerm] = []
    llm = ChatOllama(model=model, temperature=0)

    for term in metadata.murim_terms:
        if term not in existing:
            prompt = (
                f"Translate this East Asian martial arts / cultivation term to English: '{term}'\n"
                "Output ONLY the English translation, nothing else."
            )
            resp = llm.invoke([HumanMessage(content=prompt)])
            new_term = GlossaryTerm(original=term, translation=resp.content.strip())
            add_term(novel_id, new_term)
            new_terms.append(new_term)

    return format_for_prompt(novel_id), new_terms
