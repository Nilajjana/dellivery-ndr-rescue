import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

DB_FILE = "ndr.db"


@contextmanager
def connect():
    con = sqlite3.connect(DB_FILE)
    try:
        with con:  # commits on success
            yield con
    finally:
        con.close()


def init_db():
    with connect() as con:
        con.executescript("""
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY, awb TEXT, data TEXT);
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY, awb TEXT, kind TEXT,
                detail TEXT, at TEXT);
        """)


def save_conversation(cid: str, awb: str, data: dict):
    with connect() as con:
        con.execute("INSERT OR REPLACE INTO conversations VALUES (?, ?, ?)",
                    (cid, awb, json.dumps(data)))


def load_conversation(cid: str) -> dict | None:
    with connect() as con:
        row = con.execute("SELECT data FROM conversations WHERE id = ?",
                          (cid,)).fetchone()
    return json.loads(row[0]) if row else None


def add_event(awb: str, kind: str, detail: str = ""):
    with connect() as con:
        con.execute("INSERT INTO events (awb, kind, detail, at) VALUES (?, ?, ?, ?)",
                    (awb, kind, detail, datetime.now(timezone.utc).isoformat()))


def get_timeline(awb: str) -> list[dict]:
    with connect() as con:
        rows = con.execute(
            "SELECT kind, detail, at FROM events WHERE awb = ? ORDER BY id",
            (awb,)).fetchall()
    return [{"kind": k, "detail": d, "at": a} for k, d, a in rows]