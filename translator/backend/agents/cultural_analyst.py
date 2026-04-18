import json
from langchain_ollama import ChatOllama
from langchain_core.messages import SystemMessage, HumanMessage
from ..models import CulturalMetadata

_SYSTEM = """You are a linguistics expert specializing in East Asian literature (Chinese, Korean, Japanese).
Analyze the provided text and output ONLY a valid JSON object with exactly these fields:
{
  "speaker_hierarchy": "<who speaks to whom and their relationship>",
  "tone": "<e.g. archaic/formal, casual/threatening, respectful/nervous>",
  "register": "<formal | casual | archaic | mixed>",
  "murim_terms": ["<list of genre-specific terms: martial arts, cultivation, sect names, techniques>"],
  "ambiguous_pronouns": ["<list of omitted or unclear subjects/pronouns>"]
}
Output ONLY the JSON. No explanation, no markdown fences."""


def analyze(text: str, model: str = "qwen3:8b") -> CulturalMetadata:
    llm = ChatOllama(model=model, temperature=0)
    resp = llm.invoke([SystemMessage(content=_SYSTEM), HumanMessage(content=text)])
    data = json.loads(resp.content.strip())
    return CulturalMetadata(**data)
