import json
from langchain_ollama import ChatOllama
from langchain_core.messages import SystemMessage, HumanMessage

_SYSTEM = """You are a senior editor reviewing a translation from East Asian to English.
Score the translation from 0 to 100 and identify specific problems.

Check for:
- Dropped or summarized sentences (should be 0 — every sentence must appear)
- Flat "MTL feel": stiff, passive, overly literal prose
- Inconsistent character voice or tone shifts
- Unnatural English phrasing

Output ONLY this JSON (no markdown fences):
{"score": <0-100>, "critique": "<specific issues, or None if perfect>"}"""


def review(source_text: str, translated_text: str, model: str = "qwen3:8b") -> tuple[int, str]:
    llm = ChatOllama(model=model, temperature=0)
    prompt = f"ORIGINAL:\n{source_text}\n\nTRANSLATION:\n{translated_text}"
    resp = llm.invoke([SystemMessage(content=_SYSTEM), HumanMessage(content=prompt)])
    data = json.loads(resp.content.strip())
    return int(data["score"]), str(data.get("critique", "None"))
