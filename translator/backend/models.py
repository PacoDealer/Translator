from pydantic import BaseModel


class GlossaryTerm(BaseModel):
    original: str
    translation: str
    context_note: str = ""
    locked: bool = False


class CulturalMetadata(BaseModel):
    speaker_hierarchy: str
    tone: str
    register: str  # "formal" | "casual" | "archaic" | "mixed"
    murim_terms: list[str] = []
    ambiguous_pronouns: list[str] = []


class TranslationJob(BaseModel):
    source_text: str
    source_lang: str  # "zh" | "ko" | "ja"
    chapter_number: int = 1
    novel_id: str = "default"


class TranslationResult(BaseModel):
    english_text: str
    quality_score: int
    glossary_updates: list[GlossaryTerm] = []
