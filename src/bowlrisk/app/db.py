"""Saved sessions in a small SQLite file. No server."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """CREATE TABLE IF NOT EXISTS sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT, created TEXT NOT NULL, label TEXT, clip_name TEXT, view TEXT, hand TEXT,
    overall TEXT, score INTEGER, confidence TEXT, demo INTEGER NOT NULL DEFAULT 0,
    assessment TEXT NOT NULL, plan TEXT, notes TEXT)"""


def connect(path, *, check_same_thread: bool = True) -> sqlite3.Connection:
    """Open (and create) the sessions file. Streamlit runs each page load in a different thread, so the app passes
    check_same_thread=False and keeps one connection for the whole run."""
    if str(path) != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(path), check_same_thread=check_same_thread)
    con.row_factory = sqlite3.Row
    con.execute(SCHEMA)
    con.commit()
    return con


def save_session(con, *, label: str, clip_name: str, view: str, hand: str, assessment: dict, plan: dict | None = None,
                 demo: bool = False, notes: str = "") -> int:
    cur = con.execute(
        "INSERT INTO sessions (created,label,clip_name,view,hand,overall,score,confidence,demo,assessment,plan,notes) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        (datetime.now(timezone.utc).isoformat(timespec="seconds"), label, clip_name, view, hand, assessment.get("overall"),
         assessment.get("score"), assessment.get("confidence"), int(demo), json.dumps(assessment), None if plan is None else json.dumps(plan), notes))
    con.commit()
    return int(cur.lastrowid)


def list_sessions(con) -> list[dict]:
    rows = con.execute("SELECT id,created,label,clip_name,view,hand,overall,score,confidence,demo FROM sessions ORDER BY id DESC").fetchall()
    return [dict(r) for r in rows]


def get_session(con, session_id: int) -> dict | None:
    r = con.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone()
    if r is None:
        return None
    d = dict(r)
    d["assessment"] = json.loads(d["assessment"])
    d["plan"] = json.loads(d["plan"]) if d["plan"] else None
    return d


def delete_session(con, session_id: int) -> None:
    con.execute("DELETE FROM sessions WHERE id=?", (session_id,))
    con.commit()
