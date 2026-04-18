# Learnings: Non-Obvious Insights
*Things that would waste days if discovered by trial and error*

---

1. **BLEU is the wrong metric for literary translation.**
   TransAgents scored *lower* BLEU than human translators but was preferred 77.8% of the time by readers. BLEU penalizes creative word choice. Use COMET or human preference tests instead.

2. **Apple Translation framework is not enough.**
   It has no glossary injection, no style control, and no cultural adaptation. "Baek Nogwang" comes out as "White Deer Light" one chapter and "Pale Light" the next. Use it only as an offline emergency fallback.

3. **Vision framework can't extract individual CJK words — only lines.**
   `VNRecognizeTextRequest` returns line-level results for Chinese, Japanese, Korean, and Thai. This affects manga typesetting: you know *where* a line is, not where each character starts. Plan around this constraint.

4. **"Lost in the Middle" kills long-context quality.**
   Stuffing a full 500-chapter novel into Qwen3's 1M context window causes the model to lose track of early chapters. Hybrid approach is better: current chapter in full + RAG-retrieved chapter summaries + locked glossary injected at every call.

5. **Qwen3:8b supports 119 languages, including rare dialects.**
   Earlier models (Qwen2: 29 languages) miss Cantonese, Classical Chinese, and regional Korean dialects that appear in some novels. Qwen3 handles them natively.

6. **DeepSeek V3.2 is 18× cheaper than Claude Sonnet for API use.**
   $0.14/$0.28 per 1M tokens vs $3/$15. For 95% of chapters the quality gap is invisible. If adding a paid tier later: use DeepSeek for bulk, Claude only for premium/key scenes.

7. **The Prose Architect agent needs a *style* anchor, not just instructions.**
   "Translate this naturally" produces generic output. "Write like Brandon Sanderson — punchy, immersive, rhythmic" gives the model a concrete target voice. This is the single biggest quality lever.

8. **Term consistency is more important than translation perfection.**
   Readers forgive an imperfect translation of a fight scene. They do not forgive a character's name changing between chapters. Lock glossary terms early and never unlock them mid-novel.

9. **manga-ocr-base has an ONNX export (2025).**
   The original is PyTorch-only. The ONNX version (HuggingFace: l0wgear/manga-ocr-2025-onnx) can be converted to CoreML for iOS — no Python runtime needed on device.

10. **LangGraph is essential, not optional, for the revision loop.**
    A simple linear chain (LangChain) cannot loop Agent 3 back when QA score < 85. LangGraph's `add_conditional_edges` handles this natively. Don't try to implement the loop manually.

11. **Korean omits subjects constantly. Chinese omits them sometimes. Japanese omits them always.**
    The Cultural Analyst agent *must* identify ambiguous pronouns before translation. Without this step, "went to the mountain" can become "he went" or "she went" or "they went" — all wrong in different ways depending on context 50 paragraphs back.

12. **Ollama's OpenAI-compatible API means zero LangChain changes to swap models.**
    `ChatOllama(model="qwen3:8b")` → change to `"deepseek-r1:8b"` or any other Ollama model with one string change. The entire pipeline is model-agnostic.

13. **LangGraph `.stream(stream_mode="updates")` gives per-agent progress for free — no graph changes needed.**
    Calling `graph.stream(input, stream_mode="updates")` yields `{node_name: state_updates}` after each node completes. No callbacks, no refactoring — just swap `.invoke()` for `.stream()` in the UI layer. The graph code stays untouched.

14. **macOS ships Python 3.9 (from Xcode) — always use a venv with Python 3.11+ for this project.**
    The `|` union type hint syntax (`X | None`) requires Python 3.10+. System `pytest` resolves to the Xcode Python, which can't import the codebase. Fix: `source .venv/bin/activate && python -m pytest`. Never run bare `pytest`.

15. **NiceGUI is the only Python UI framework that supports a true CAT-tool layout.**
    Streamlit and Gradio are top-down column renderers — they can't produce a fixed left sidebar + flex center + fixed right sidebar + fixed footer in one viewport without scrolling. NiceGUI's Quasar/Vue backing gives you genuine CSS flexbox layouts from Python. Use `flex: 1; min-height: 0` on the center column and `height: 100vh` with `overflow: hidden` on the root to keep everything on one screen.

16. **pytest `conftest.py` fixtures eliminate test boilerplate — especially for shared mocks and temp resources.**
    The `client` fixture (`with TestClient(app) as c: yield c`) ensures FastAPI lifespan events fire and clean up per test. The `glossary_db` fixture (`with patch("backend.glossary.DB_PATH", tmp_path/"glossary.db")`) avoids polluting `data/glossary.db` during tests. Both belong in `conftest.py`, not duplicated per test file.

17. **NiceGUI + background thread + queue is the correct pattern for long-running LLM calls.**
    NiceGUI's event loop is async but LangGraph `.stream()` is synchronous (ChatOllama uses `DispatchSemaphore`). Run the graph in `threading.Thread(target=..., daemon=True)` and push results into a `queue.Queue`. In the async UI handler, consume with `await asyncio.to_thread(q.get)`. This keeps the UI responsive and lets you push incremental updates (translation text, quality score, progress icons) as each agent finishes.
