# Research: Literary Translation Engine
*Compiled: 2026-04-16 — Sources cited at bottom*

---

## 1. Best Models for JP/KR/CN → EN Literary Translation

### Open-Source / Free (via Ollama)
| Model | Best For | Size | Notes |
|---|---|---|---|
| **Qwen3:8b** | Primary — Korean + Chinese | ~5 GB | 119 languages, thinking mode for complex metaphors, best free CJK model |
| **Qwen3:4b** | Low-end hardware fallback | ~2.5 GB | Acceptable quality; runs on older Macs/Linux machines |
| **Qwen3:72b** | Max quality (if hardware allows) | ~45 GB | State-of-art for Korean honorifics (Banmal vs Jondaemal) |
| **DeepSeek-V3** | Chinese Wuxia/Xianxia | 671B (MoE) | Native understanding of "Face" (Mianzi), sect hierarchies; heavy |

### Closed API (for future paid tier)
| Model | COMET Score | Cost (in/out per 1M) | Best For |
|---|---|---|---|
| Claude Sonnet 4.6 | 0.885 (0.880 JP, 0.878 ZH) | $3 / $15 | Literary prose, tone preservation |
| DeepSeek V3.2 API | ~0.79 | $0.14 / $0.28 | Budget bulk translation |

**Decision**: Use **Qwen3:8b via Ollama** — free, local, cross-platform, supports all 3 source languages.

---

## 2. Multi-Agent Architecture Research

### TransAgents (TACL 2025 — arXiv:2405.11804)
The only peer-reviewed multi-agent literary translation system. Key findings:
- **6 agents**: CEO, Senior Editor, Junior Editor, Translator, Localization Specialist, Proofreader
- **2 phases**: Preparation (translation guidelines) → Execution (translate → localize → proofread → QA)
- **Results**: 80× cheaper than human translators; preferred by human judges 77.8% of the time for fantasy/romance
- **Important**: Lower BLEU scores than human translation — but better human preference. BLEU is the wrong metric for literary work.
- GitHub: https://github.com/minghao-wu/transagents

### Our Simplified Pipeline (4 agents, adapted)
`Cultural Analyst → Glossary Enforcer → Prose Architect → QA Editor`
- Simpler than TransAgents but covers the critical bottlenecks
- QA Editor creates a feedback loop (LangGraph cyclic graph)

---

## 3. Datasets for Fine-Tuning (Future)

| Dataset | Languages | Size | Access |
|---|---|---|---|
| **GuoFeng Webnovel V2** | ZH→EN (+ DE, RU) | 22,567 chapters, 179 novels, 14 genres | CC-BY 4.0; register at github.com/longyuewangdcu/GuoFeng-Webnovel |
| **WMT 2024 Literary** | Multiple | Shared task | statmt.org/wmt24/literary-translation-task |
| **ParallelFiction-Ja_En** | JA→EN | 100k web novel chapters | HuggingFace |
| **CLIcK** | KO→EN | 1,995 pairs | Korean cultural/linguistic benchmark |
| **shaido987/novel-dataset** | EN metadata | 22,567+ novels | GitHub |

---

## 4. iOS / On-Device (Future Phase)

### Apple Translation Framework (iOS 17.4+)
- Supports JP, KR, ZH (Simplified + Traditional)
- SwiftUI-only; ~19 languages; on-device bundles
- **Not suitable as primary engine** — no glossary injection, no style control
- Good as emergency fallback only

### Apple MLX Swift (WWDC 2025)
- Apple's official ML framework for iPhone/Mac/iPad
- Qwen3.5-4B @ 4-bit (~2.5 GB) runs at 5–30 tok/s on iPhone 15 Pro
- Single `mlx-lm` library; Swift API available
- Reference: developer.apple.com/videos/play/wwdc2025/298/

### Apple Vision Framework
- `VNRecognizeTextRequest` supports JP, KR, ZH OCR natively (no download)
- Chinese uses a separate dedicated model; set `recognitionLanguages` correctly
- **Limitation**: No individual word extraction for CJK — line-level only

---

## 5. Manga Translation Pipeline (Future Phase)

Standard pipeline used by comic-translate, manga-image-translator, koharu:

```
Image → Text Detection → OCR → Inpainting → Translation → Typesetting
```

| Stage | Best Model | Notes |
|---|---|---|
| Text Detection | RT-DETR-v2 | Trained on 11k manga/manhwa/western comics |
| OCR | manga-ocr-base (kha-white) | 444 MB; ONNX version available (2025) |
| OCR (iOS) | VNRecognizeTextRequest | Built-in; less accurate on complex manga fonts |
| Inpainting | LaMa (manga-finetuned) | Samsung AI; removes text cleanly |
| Translation | Same 4-agent pipeline | Feed full page text to LLM |

Reference projects:
- manga-image-translator (zyddnys): full pipeline, REST API on port 8001
- comic-translate (ogkalu2): supports Claude/GPT/Gemini; RT-DETR-v2 + LaMa
- manga-ocr (kha-white): ONNX version for cross-platform use

---

## 6. Consistency Management (Long Novels)

**Problem**: 500-chapter novels need "Baek Nogwang" to always translate the same way.

**Solutions**:
1. **Persistent Glossary** (SQLite): locked term → translation mappings, injected into every prompt
2. **RAG / Vector DB** (ChromaDB): stores 1,000-word chapter summaries; retrieves relevant context at inference
3. **Long-context models**: Qwen3 (1M tokens), Gemini 1.5 Pro (2M tokens) can hold entire books

**Key finding**: "Lost in the Middle" effect — blindly stuffing full novel context degrades quality. Hybrid approach (glossary + chapter summaries via RAG) is better.

---

## 7. Quality Evaluation Metrics

| Metric | Use | Notes |
|---|---|---|
| **COMET** | Primary automatic | Best correlation with human judgment |
| **xCOMET** | Error detection | Sentence-level + error span; 2024 TACL |
| **BLEU** | Avoid for literary | Poor proxy; TransAgents had lower BLEU but better quality |
| **Human MHP** | Gold standard | Monolingual Human Preference (target language readers) |
| **LLM-as-Judge** | Scalable eval | Use Claude/GPT-4 to compare translations |

---

## Sources
- [Best LLM for Translation 2026 — Novi AI](https://www.noviai.ai/models-prompts/best-llm-for-translation/)
- [TransAgents Paper arXiv:2405.11804](https://arxiv.org/abs/2405.11804)
- [manga-image-translator](https://github.com/zyddnys/manga-image-translator)
- [comic-translate](https://github.com/ogkalu2/comic-translate)
- [manga-ocr](https://github.com/kha-white/manga-ocr)
- [GuoFeng Webnovel Dataset](https://github.com/longyuewangdcu/GuoFeng-Webnovel)
- [Apple MLX WWDC25](https://developer.apple.com/videos/play/wwdc2025/298/)
- [Apple Translation Framework](https://developer.apple.com/documentation/translation/)
- [WMT 2024 Literary Task](https://www2.statmt.org/wmt24/literary-translation-task.html)
- [Qwen3 Technical Report arXiv:2505.09388](https://arxiv.org/html/2505.09388v1)
- [LLM API Pricing 2026](https://www.tldl.io/resources/llm-api-pricing-2026)
- [Context-Informed Manga Translation COLING 2025](https://aclanthology.org/2025.coling-main.232.pdf)
- [Aidoku iOS Reader](https://github.com/Aidoku/Aidoku)
