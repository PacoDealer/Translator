import os
from pathlib import Path
import sqlite3

DB_PATH = Path(os.getenv("DATA_DIR", "data")) / "glossary.db"


def _conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS chapters (
            novel_id        TEXT NOT NULL,
            chapter_number  INTEGER NOT NULL,
            source_text     TEXT NOT NULL,
            translation     TEXT NOT NULL,
            quality_score   INTEGER NOT NULL,
            created_at      TEXT DEFAULT (datetime('now')),
            PRIMARY KEY (novel_id, chapter_number)
        )
    """)
    conn.commit()
    return conn


def save_chapter(novel_id: str, chapter_number: int, source_text: str,
                 translation: str, quality_score: int) -> None:
    conn = _conn()
    conn.execute(
        "INSERT OR REPLACE INTO chapters "
        "(novel_id, chapter_number, source_text, translation, quality_score) "
        "VALUES (?,?,?,?,?)",
        (novel_id, chapter_number, source_text, translation, quality_score),
    )
    conn.commit()
    conn.close()


def get_chapters(novel_id: str) -> list[dict]:
    conn = _conn()
    rows = conn.execute(
        "SELECT chapter_number, source_text, translation, quality_score "
        "FROM chapters WHERE novel_id=? ORDER BY chapter_number",
        (novel_id,),
    ).fetchall()
    conn.close()
    return [
        {"chapter": r[0], "source": r[1], "translation": r[2], "score": r[3]}
        for r in rows
    ]


def delete_chapter(novel_id: str, chapter_number: int) -> None:
    conn = _conn()
    conn.execute(
        "DELETE FROM chapters WHERE novel_id=? AND chapter_number=?",
        (novel_id, chapter_number),
    )
    conn.commit()
    conn.close()


def next_chapter_number(novel_id: str) -> int:
    conn = _conn()
    row = conn.execute(
        "SELECT COALESCE(MAX(chapter_number), 0) + 1 FROM chapters WHERE novel_id=?",
        (novel_id,),
    ).fetchone()
    conn.close()
    return row[0]
