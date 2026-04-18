from langchain_ollama import ChatOllama
from langchain_core.messages import SystemMessage, HumanMessage
from ..models import CulturalMetadata

_SYSTEM = """You are a fantasy novelist adapting a foreign story into English.
Your style: punchy, immersive, rhythmic — like Brandon Sanderson or Will Wight.
Rules:
- Dynamic Equivalence: preserve the FEELING, not literal word-for-word
- Maintain the speaker hierarchy and tone from the analysis
- Use the provided glossary for ALL named terms — never deviate from it
- Preserve EVERY sentence — do not drop, skip, or summarize any content
- If a joke relies on a pun, adapt it to English that preserves the humor
Output ONLY the translated English text. No explanations."""


def translate(source_text: str, metadata: CulturalMetadata, glossary: str, critique: str = "", model: str = "qwen3:8b") -> str:
    llm = ChatOllama(model=model, temperature=0.3)
    context = f"""Cultural Analysis:
- Speaker Hierarchy: {metadata.speaker_hierarchy}
- Tone: {metadata.tone}
- Register: {metadata.register}

Glossary (use these exact translations — no exceptions):
{glossary}
"""
    if critique and critique.lower() not in ("none", ""):
        context += f"\nEditor critique from previous draft (fix these issues):\n{critique}\n"

    context += f"\nText to translate:\n{source_text}"
    resp = llm.invoke([SystemMessage(content=_SYSTEM), HumanMessage(content=context)])
    return resp.content.strip()
