import json
import os
import sqlite3
from contextlib import contextmanager
from uuid import uuid4

@contextmanager
def connection():
    db = sqlite3.connect(os.getenv("EVIDENCE_DB", "evidence.sqlite3"), timeout=10)
    db.row_factory = sqlite3.Row
    try:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS evidence (id TEXT PRIMARY KEY, source TEXT NOT NULL, text TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, status TEXT NOT NULL, result TEXT);
        """)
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

def new_run():
    run_id = str(uuid4())
    with connection() as db:
        db.execute("INSERT INTO runs VALUES (?, 'queued', NULL)", (run_id,))
    return run_id

def update_run(run_id, status, result=None):
    with connection() as db:
        db.execute("UPDATE runs SET status=?, result=? WHERE id=?", (status, json.dumps(result), run_id))

def get_run(run_id):
    with connection() as db:
        row = db.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
    if row is None:
        return None
    return {"id": row["id"], "status": row["status"], "result": json.loads(row["result"]) if row["result"] else None}

