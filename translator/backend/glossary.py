import os
from pathlib import Path
import sqlite3
from .models import GlossaryTerm

DB_PATH = Path(os.getenv("DATA_DIR", "data")) / "glossary.db"


def _conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS terms (
            novel_id     TEXT NOT NULL,
            original     TEXT NOT NULL,
            translation  TEXT NOT NULL,
            context_note TEXT DEFAULT '',
            locked       INTEGER DEFAULT 0,
            PRIMARY KEY (novel_id, original)
        )
    """)
    conn.commit()
    return conn


def add_term(novel_id: str, term: GlossaryTerm) -> None:
    conn = _conn()
    conn.execute(
        "INSERT OR REPLACE INTO terms VALUES (?,?,?,?,?)",
        (novel_id, term.original, term.translation, term.context_note, int(term.locked)),
    )
    conn.commit()
    conn.close()


def get_all(novel_id: str) -> list[GlossaryTerm]:
    conn = _conn()
    rows = conn.execute(
        "SELECT original, translation, context_note, locked FROM terms WHERE novel_id=?",
        (novel_id,),
    ).fetchall()
    conn.close()
    return [GlossaryTerm(original=r[0], translation=r[1], context_note=r[2], locked=bool(r[3])) for r in rows]


def delete_term(novel_id: str, original: str) -> None:
    conn = _conn()
    conn.execute("DELETE FROM terms WHERE novel_id=? AND original=?", (novel_id, original))
    conn.commit()
    conn.close()


def toggle_lock(novel_id: str, original: str) -> bool:
    conn = _conn()
    row = conn.execute(
        "SELECT locked FROM terms WHERE novel_id=? AND original=?", (novel_id, original)
    ).fetchone()
    if row is None:
        conn.close()
        return False
    new_locked = 1 - row[0]
    conn.execute(
        "UPDATE terms SET locked=? WHERE novel_id=? AND original=?",
        (new_locked, novel_id, original),
    )
    conn.commit()
    conn.close()
    return bool(new_locked)


def get_all_novels() -> list[str]:
    conn = _conn()
    rows = conn.execute("SELECT DISTINCT novel_id FROM terms ORDER BY novel_id").fetchall()
    conn.close()
    return [r[0] for r in rows]


def format_for_prompt(novel_id: str) -> str:
    terms = get_all(novel_id)
    if not terms:
        return "No glossary entries yet."
    lines = []
    for t in terms:
        line = f"- {t.original} → {t.translation}"
        if t.context_note:
            line += f"  [{t.context_note}]"
        lines.append(line)
    return "\n".join(lines)
