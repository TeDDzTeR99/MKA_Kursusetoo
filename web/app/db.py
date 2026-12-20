import os
import sqlite3
from pathlib import Path

WEB_DIR = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.environ.get("ERW_DB", WEB_DIR.parent / "MKA_KursuseToo" / "elden_ring_weapons.db"))


def query(sql: str, params: dict | tuple = ()) -> list[dict]:
    # mode=ro: the site never writes, and a bug can't damage the data
    conn = sqlite3.connect(f"file:{DB_PATH.as_posix()}?mode=ro", uri=True)
    try:
        conn.row_factory = sqlite3.Row
        return [dict(r) for r in conn.execute(sql, params)]
    finally:
        conn.close()


def parse_id(text: str | None) -> int | None:
    """A URL part as a number SQLite can hold, or None. str.isdigit alone lets in '²' and 40-digit numbers."""
    if text and text.isascii() and text.isdigit() and len(text) <= 18:
        return int(text)
    return None
