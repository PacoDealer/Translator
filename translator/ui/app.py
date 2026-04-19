import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import asyncio
import queue
import threading

from nicegui import ui
from backend.graph import build_graph
import json
from backend.glossary import get_all, add_term, delete_term, toggle_lock, get_all_novels
from backend.chapters import save_chapter, get_chapters, delete_chapter, next_chapter_number
from backend.models import TranslationJob, GlossaryTerm

AGENTS = ["analyst", "glossary", "prose", "editor"]
AGENT_LABELS = {
    "analyst": "Cultural Analyst",
    "glossary": "Glossary",
    "prose": "Prose Architect",
    "editor": "QA Editor",
}
LANGUAGES = {"ko": "Korean", "zh": "Chinese", "ja": "Japanese"}
MODELS = ["qwen3:8b", "qwen3:4b", "qwen3:14b", "deepseek-r1:8b"]

def _load_history(novel_id: str) -> list[dict]:
    return get_chapters(novel_id)


_state = {
    "novel_id": "my-novel",
    "source_lang": "ko",
    "model": "qwen3:8b",
    "history": _load_history("my-novel"),
    "progress": {n: "pending" for n in AGENTS},
    "is_running": False,
}
_ui: dict = {}

_COMMON_STYLE = """
<style>
  body { background: #0f0f17 !important; }
  .q-page { background: #0f0f17 !important; }
  .nicegui-content {
    padding: 0 !important;
    display: flex !important;
    flex-direction: column !important;
    height: 100vh !important;
    overflow: hidden !important;
  }
</style>
"""


def _refresh_glossary() -> None:
    if "glossary_table" not in _ui:
        return
    terms = get_all(_state["novel_id"])
    _ui["glossary_table"].rows = [
        {
            "id": i,
            "original": t.original,
            "translation": t.translation,
            "note": t.context_note or "—",
            "locked": "🔒" if t.locked else "",
        }
        for i, t in enumerate(terms)
    ]
    _ui["glossary_table"].update()


async def _run_translation(source_text: str) -> None:
    if _state["is_running"] or not source_text.strip():
        return

    _state["is_running"] = True
    _state["progress"] = {n: "pending" for n in AGENTS}
    _state["progress"]["analyst"] = "running"

    _ui["translation_area"].set_value("")
    _ui["score_label"].set_text("Quality: —")
    _ui["translate_btn"].disable()
    _ui["progress_row"].refresh()

    job = TranslationJob(
        source_text=source_text,
        source_lang=_state["source_lang"],
        novel_id=_state["novel_id"],
        chapter_number=next_chapter_number(_state["novel_id"]),
    )

    q: queue.Queue = queue.Queue()
    graph = build_graph()

    def _stream() -> None:
        try:
            for chunk in graph.stream(
                {"job": job, "model": _state["model"], "iterations": 0},
                stream_mode="updates",
            ):
                q.put(("chunk", chunk))
        except Exception as exc:
            q.put(("error", str(exc)))
        finally:
            q.put(("done", None))

    threading.Thread(target=_stream, daemon=True).start()

    draft, score = "", 0

    while True:
        kind, payload = await asyncio.to_thread(q.get)

        if kind == "error":
            ui.notify(f"Translation failed: {payload}", type="negative")
            break

        if kind == "done":
            break

        node = list(payload.keys())[0]
        updates = payload[node]

        _state["progress"][node] = "done"
        idx = AGENTS.index(node)
        if idx + 1 < len(AGENTS):
            _state["progress"][AGENTS[idx + 1]] = "running"

        if "draft" in updates:
            draft = updates["draft"]
            _ui["translation_area"].set_value(draft)

        if "quality_score" in updates:
            score = updates["quality_score"]
            _ui["score_label"].set_text(f"Quality: {score}/100")

        _ui["progress_row"].refresh()

    save_chapter(_state["novel_id"], job.chapter_number, source_text, draft, score)
    _state["history"] = _load_history(_state["novel_id"])
    _state["is_running"] = False
    _ui["translate_btn"].enable()
    _ui["history_list"].refresh()
    _refresh_glossary()


@ui.page("/")
def page() -> None:
    ui.colors(primary="#6366f1", secondary="#1e1e2e", accent="#a78bfa")
    ui.add_head_html(_COMMON_STYLE)

    # ── Header ────────────────────────────────────────────────────────────────
    with ui.row().classes("w-full items-center gap-4 px-4 py-2 bg-[#1a1a2e] border-b border-[#2d2d4e]"):
        ui.label("📖 Translator").classes("text-xl font-bold text-indigo-400 mr-2")

        novel_input = ui.input("Novel ID", value=_state["novel_id"]).classes("w-36")

        def on_novel_change() -> None:
            _state["novel_id"] = novel_input.value
            _state["history"] = _load_history(_state["novel_id"])
            _refresh_glossary()
            _ui["history_list"].refresh()

        novel_input.on("blur", lambda _: on_novel_change())

        lang_select = ui.select(LANGUAGES, value=_state["source_lang"], label="Language").classes("w-36")
        lang_select.on_value_change(lambda e: _state.update({"source_lang": e.value}))

        model_select = ui.select(MODELS, value=_state["model"], label="Model").classes("w-36")
        model_select.on_value_change(lambda e: _state.update({"model": e.value}))

        ui.space()
        ui.link("Glossary Manager →", "/glossary").classes("text-sm text-indigo-400 hover:text-indigo-300")

    # ── 3-column body ─────────────────────────────────────────────────────────
    with ui.row().classes("w-full gap-0").style("flex: 1; min-height: 0; overflow: hidden;"):

        # Left: Session history
        with ui.column().classes(
            "w-44 min-w-[160px] h-full bg-[#12121f] border-r border-[#2d2d4e] p-2 gap-1"
        ).style("overflow-y: auto;"):
            ui.label("Session").classes(
                "text-xs text-slate-400 font-semibold uppercase tracking-wider mb-1"
            )

            def _load_chapter(entry: dict) -> None:
                _ui["source_area"].set_value(entry["source"])
                _ui["translation_area"].set_value(entry["translation"])
                _ui["score_label"].set_text(f"Quality: {entry['score']}/100")

            @ui.refreshable
            def history_list() -> None:
                if not _state["history"]:
                    ui.label("No chapters yet").classes("text-xs text-slate-500 italic")
                    return
                for entry in reversed(_state["history"]):
                    s = entry["score"]
                    badge = (
                        "text-green-400" if s >= 85
                        else "text-yellow-400" if s >= 70
                        else "text-red-400"
                    )
                    e = entry  # capture for lambda
                    with ui.row().classes(
                        "w-full items-center gap-1 rounded px-1 py-1 bg-[#1a1a2e] mb-1 "
                        "cursor-pointer hover:bg-[#252540]"
                    ).on("click", lambda _, en=e: _load_chapter(en)):
                        ui.label(f"Ch {entry['chapter']}").classes("text-sm text-slate-300")
                        ui.label(str(s)).classes(f"text-xs font-bold {badge} ml-auto")

            history_list()
            _ui["history_list"] = history_list

            ui.space()
            def _clear_history() -> None:
                for entry in _state["history"]:
                    delete_chapter(_state["novel_id"], entry["chapter"])
                _state["history"] = []
                history_list.refresh()

            ui.button("Clear", on_click=_clear_history).props("flat size=sm").classes(
                "text-slate-400 w-full mt-2"
            )

        # Center: Source + Translation
        with ui.column().classes("flex-1 p-3 gap-2").style("min-width: 0; overflow: hidden;"):
            ui.label("Source Text").classes(
                "text-xs text-slate-400 font-semibold uppercase tracking-wider"
            )
            source_area = (
                ui.textarea(placeholder="Paste chapter text here…")
                .classes("w-full")
                .props("rows=9 outlined dark")
            )
            _ui["source_area"] = source_area

            ui.label("Translation").classes(
                "text-xs text-slate-400 font-semibold uppercase tracking-wider mt-1"
            )
            translation_area = (
                ui.textarea(placeholder="Translation will appear here…")
                .classes("w-full")
                .props("rows=9 outlined dark readonly")
            )
            _ui["translation_area"] = translation_area

            with ui.row().classes("w-full items-center gap-3 mt-1"):
                translate_btn = ui.button(
                    "▶  Translate",
                    on_click=lambda: asyncio.create_task(
                        _run_translation(source_area.value)
                    ),
                ).props("unelevated").classes("bg-indigo-600 text-white px-6")
                _ui["translate_btn"] = translate_btn

                score_label = ui.label("Quality: —").classes("text-sm text-slate-400")
                _ui["score_label"] = score_label

        # Right: Glossary
        with ui.column().classes(
            "w-64 min-w-[220px] h-full bg-[#12121f] border-l border-[#2d2d4e] p-2 gap-1"
        ).style("overflow-y: auto;"):
            ui.label("Glossary").classes(
                "text-xs text-slate-400 font-semibold uppercase tracking-wider mb-1"
            )

            columns = [
                {"name": "original", "label": "Source", "field": "original", "align": "left"},
                {"name": "translation", "label": "→ English", "field": "translation", "align": "left"},
                {"name": "locked", "label": "", "field": "locked", "align": "center"},
            ]
            glossary_table = (
                ui.table(columns=columns, rows=[], row_key="id")
                .classes("w-full")
                .props("dense flat dark")
            )
            glossary_table.add_slot(
                "body-cell-original",
                "<q-td :props='props'>"
                "<span style='color:#a78bfa;font-weight:500'>{{ props.value }}</span>"
                "</q-td>",
            )
            _ui["glossary_table"] = glossary_table
            _refresh_glossary()

            ui.separator().classes("my-2")
            ui.label("Add Term").classes("text-xs text-slate-400 font-semibold")

            new_orig = ui.input("Source term").classes("w-full")
            new_trans = ui.input("English translation").classes("w-full")
            new_note = ui.input("Context note (optional)").classes("w-full")
            new_locked = ui.checkbox("Lock this term")

            def _add_term() -> None:
                if not new_orig.value or not new_trans.value:
                    ui.notify("Source and translation are required", type="warning")
                    return
                add_term(
                    _state["novel_id"],
                    GlossaryTerm(
                        original=new_orig.value,
                        translation=new_trans.value,
                        context_note=new_note.value or "",
                        locked=new_locked.value,
                    ),
                )
                for field in (new_orig, new_trans, new_note):
                    field.set_value("")
                new_locked.set_value(False)
                _refresh_glossary()
                ui.notify("Term added", type="positive")

            ui.button("Add Term", on_click=_add_term).props("unelevated size=sm").classes(
                "bg-indigo-600 text-white w-full mt-1"
            )

    # ── Bottom: Agent progress ────────────────────────────────────────────────
    with ui.row().classes(
        "w-full items-center gap-2 px-4 py-2 bg-[#1a1a2e] border-t border-[#2d2d4e]"
    ):
        @ui.refreshable
        def progress_row() -> None:
            for i, agent in enumerate(AGENTS):
                status = _state["progress"].get(agent, "pending")
                if status == "done":
                    icon, color = "check_circle", "text-green-400"
                elif status == "running":
                    icon, color = "sync", "text-indigo-400"
                else:
                    icon, color = "radio_button_unchecked", "text-slate-500"
                with ui.row().classes("items-center gap-1"):
                    ui.icon(icon, size="sm").classes(color)
                    ui.label(AGENT_LABELS[agent]).classes(f"text-sm {color}")
                if i < len(AGENTS) - 1:
                    ui.label("→").classes("text-slate-500 text-sm mx-1")

        progress_row()
        _ui["progress_row"] = progress_row


@ui.page("/glossary")
def glossary_page() -> None:
    ui.colors(primary="#6366f1", secondary="#1e1e2e", accent="#a78bfa")
    ui.add_head_html(_COMMON_STYLE)

    # local reactive state
    gstate: dict = {"novel_id": _state["novel_id"], "filter": ""}

    # ── Header ────────────────────────────────────────────────────────────────
    with ui.row().classes("w-full items-center gap-4 px-4 py-2 bg-[#1a1a2e] border-b border-[#2d2d4e]"):
        ui.link("← Translator", "/").classes("text-sm text-indigo-400 hover:text-indigo-300 mr-2")
        ui.label("Glossary Manager").classes("text-xl font-bold text-indigo-400")

        novels = get_all_novels() or [gstate["novel_id"]]
        if gstate["novel_id"] not in novels:
            novels.insert(0, gstate["novel_id"])

        novel_sel = ui.select(novels, value=gstate["novel_id"], label="Novel").classes("w-44")

    # ── Body ──────────────────────────────────────────────────────────────────
    with ui.column().classes("flex-1 p-4 gap-3").style("overflow: hidden; min-height: 0;"):

        # toolbar: search + export + import
        with ui.row().classes("w-full items-center gap-3"):
            filter_input = ui.input(placeholder="Filter terms…").classes("flex-1").props("outlined dense dark clearable")
            ui.button("Export JSON", icon="download", on_click=lambda: _export()).props(
                "unelevated size=sm"
            ).classes("bg-slate-700 text-white")
            ui.upload(
                label="Import JSON",
                on_upload=lambda e: _import(e),
                auto_upload=True,
            ).props("accept=.json flat dense dark").classes("text-slate-300")

        columns = [
            {"name": "original",    "label": "Source",      "field": "original",    "align": "left",   "sortable": True},
            {"name": "translation", "label": "→ English",   "field": "translation", "align": "left",   "sortable": True},
            {"name": "note",        "label": "Note",        "field": "note",        "align": "left"},
            {"name": "locked",      "label": "Locked",      "field": "locked",      "align": "center"},
            {"name": "actions",     "label": "",            "field": "actions",     "align": "center"},
        ]

        table = (
            ui.table(columns=columns, rows=[], row_key="original")
            .classes("w-full flex-1")
            .props("flat dark dense virtual-scroll")
            .style("flex: 1; min-height: 0; overflow: auto;")
        )

        # custom cell slots
        table.add_slot(
            "body-cell-original",
            "<q-td :props='props'>"
            "<span style='color:#a78bfa;font-weight:500'>{{ props.value }}</span>"
            "</q-td>",
        )
        table.add_slot(
            "body-cell-locked",
            "<q-td :props='props'>"
            "<q-icon :name=\"props.value ? 'lock' : 'lock_open'\" "
            ":color=\"props.value ? 'amber' : 'grey'\" size='sm' />"
            "</q-td>",
        )
        table.add_slot(
            "body-cell-actions",
            "<q-td :props='props'>"
            "<q-btn flat dense round icon='lock' size='sm' color='amber' "
            "@click=\"$emit('toggle', props.row)\" />"
            "<q-btn flat dense round icon='delete' size='sm' color='red-4' "
            "@click=\"$emit('delete', props.row)\" />"
            "</q-td>",
        )

        # bottom: add term form
        ui.separator().classes("mt-2")
        ui.label("Add Term").classes("text-xs text-slate-400 font-semibold uppercase tracking-wider")
        with ui.row().classes("w-full items-end gap-2 flex-wrap"):
            inp_orig  = ui.input("Source term").classes("w-40").props("outlined dense dark")
            inp_trans = ui.input("English translation").classes("w-48").props("outlined dense dark")
            inp_note  = ui.input("Context note").classes("w-48").props("outlined dense dark")
            chk_lock  = ui.checkbox("Lock").classes("text-slate-300")
            ui.button("Add", icon="add", on_click=lambda: _add()).props("unelevated size=sm").classes(
                "bg-indigo-600 text-white"
            )

    # ── Logic ─────────────────────────────────────────────────────────────────

    def _rows() -> list[dict]:
        terms = get_all(gstate["novel_id"])
        q = gstate["filter"].lower()
        return [
            {
                "original":    t.original,
                "translation": t.translation,
                "note":        t.context_note or "—",
                "locked":      t.locked,
            }
            for t in terms
            if not q or q in t.original.lower() or q in t.translation.lower()
        ]

    def _reload() -> None:
        table.rows = _rows()
        table.update()

    def _add() -> None:
        if not inp_orig.value or not inp_trans.value:
            ui.notify("Source and translation are required", type="warning")
            return
        add_term(
            gstate["novel_id"],
            GlossaryTerm(
                original=inp_orig.value,
                translation=inp_trans.value,
                context_note=inp_note.value or "",
                locked=chk_lock.value,
            ),
        )
        for f in (inp_orig, inp_trans, inp_note):
            f.set_value("")
        chk_lock.set_value(False)
        _reload()
        ui.notify("Term added", type="positive")

    def _export() -> None:
        terms = get_all(gstate["novel_id"])
        data = [t.model_dump() for t in terms]
        filename = f"{gstate['novel_id']}-glossary.json"
        ui.download(json.dumps(data, ensure_ascii=False, indent=2).encode(), filename)

    def _import(e) -> None:
        try:
            items = json.loads(e.content.read())
            for item in items:
                add_term(gstate["novel_id"], GlossaryTerm(**item))
            _reload()
            ui.notify(f"Imported {len(items)} terms", type="positive")
        except Exception as exc:
            ui.notify(f"Import failed: {exc}", type="negative")

    def _on_novel_change(value: str) -> None:
        gstate["novel_id"] = value
        _reload()

    def _on_filter_change(value: str) -> None:
        gstate["filter"] = value
        _reload()

    table.on("toggle", lambda e: (
        toggle_lock(gstate["novel_id"], e.args["original"]),
        _reload(),
    ))
    table.on("delete", lambda e: (
        delete_term(gstate["novel_id"], e.args["original"]),
        _reload(),
        ui.notify("Term deleted", type="info"),
    ))

    novel_sel.on_value_change(lambda e: _on_novel_change(e.value))
    filter_input.on_value_change(lambda e: _on_filter_change(e.value or ""))

    _reload()


import os as _os
_port = int(_os.getenv("PORT", "8080"))
ui.run(
    title="Translator",
    dark=True,
    port=_port,
    host="0.0.0.0",
    reload=False,
    show=_os.getenv("DISPLAY_UI", "true").lower() == "true",
    favicon="📖",
)
