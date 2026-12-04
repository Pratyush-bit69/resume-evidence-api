import json
import os
import sqlite3
import threading
from contextlib import contextmanager
from uuid import uuid4

_SCHEMA = """
CREATE TABLE IF NOT EXISTS evidence (id TEXT PRIMARY KEY, source TEXT NOT NULL, text TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, status TEXT NOT NULL, result TEXT);
"""

_init_lock = threading.Lock()
_initialized_paths: set[str] = set()


def _db_path() -> str:
    return os.getenv("EVIDENCE_DB", "evidence.sqlite3")


def init_db(db_path: str | None = None) -> None:
    path = db_path or _db_path()
    with _init_lock:
        db = sqlite3.connect(path, timeout=10)
        try:
            db.execute("PRAGMA journal_mode=WAL;")
            db.execute("PRAGMA busy_timeout=5000;")
            db.executescript(_SCHEMA)
            db.commit()
        finally:
            db.close()
        _initialized_paths.add(path)


@contextmanager
def connection():
    path = _db_path()
    if path not in _initialized_paths or (path != ":memory:" and not os.path.exists(path)):
        init_db(path)
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA busy_timeout=5000;")
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def add_evidence(source, text):
    item = {"id": str(uuid4()), "source": source, "text": text}
    with connection() as db:
        db.execute("INSERT INTO evidence VALUES (:id, :source, :text)", item)
    return item


def all_evidence():
    with connection() as db:
        return [dict(row) for row in db.execute("SELECT * FROM evidence ORDER BY id")]


def delete_evidence(item_id: str) -> bool:
    with connection() as db:
        cursor = db.execute("DELETE FROM evidence WHERE id=?", (item_id,))
        return cursor.rowcount > 0


def new_run():
    run_id = str(uuid4())
    with connection() as db:
        db.execute("INSERT INTO runs VALUES (?, 'queued', NULL)", (run_id,))
    return run_id


def update_run(run_id, status, result=None):
    payload = None if result is None else json.dumps(result)
    with connection() as db:
        db.execute("UPDATE runs SET status=?, result=? WHERE id=?", (status, payload, run_id))


def get_run(run_id):
    with connection() as db:
        row = db.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
    if row is None:
        return None
    return {"id": row["id"], "status": row["status"], "result": json.loads(row["result"]) if row["result"] is not None else None}

