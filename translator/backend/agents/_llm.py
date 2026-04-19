import os
from langchain_ollama import ChatOllama


def get_llm(model: str, temperature: float = 0.0) -> ChatOllama:
    base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    return ChatOllama(model=model, temperature=temperature, base_url=base_url)
