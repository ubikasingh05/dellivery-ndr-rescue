"""SQLite storage. API keys are never stored here."""
import hashlib
import json
import os
import sqlite3
import threading
from datetime import datetime, timezone

lock = threading.RLock()
db = sqlite3.connect(os.getenv("DB_PATH", "ndr.db"), check_same_thread=False)
db.executescript("""
CREATE TABLE IF NOT EXISTS conversations (id TEXT PRIMARY KEY, awb TEXT, state TEXT);
CREATE TABLE IF NOT EXISTS events (awb TEXT, at TEXT, kind TEXT, detail TEXT);
CREATE TABLE IF NOT EXISTS bookings (ndr_id TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS optouts (phone_hash TEXT PRIMARY KEY);
""")


def _run(sql, args=()):
    with lock, db:
        return db.execute(sql, args).fetchall()


def save(cid, state):
    _run("INSERT OR REPLACE INTO conversations VALUES (?,?,?)",
         (cid, state["awb"], json.dumps(state, ensure_ascii=False)))


def load(cid):
    rows = _run("SELECT state FROM conversations WHERE id=?", (cid,))
    return json.loads(rows[0][0]) if rows else None


def all_conversations():
    return [(cid, json.loads(s)) for cid, s in _run("SELECT id, state FROM conversations")]


def timeline(awb):
    rows = _run("SELECT at, kind, detail FROM events WHERE awb=? ORDER BY rowid", (awb,))
    return [{"at": a, "kind": k, "detail": d} for a, k, d in rows]


def event(awb, kind, detail=""):
    _run("INSERT INTO events VALUES (?,?,?,?)",
         (awb, datetime.now(timezone.utc).isoformat(), kind, detail))


def claim(ndr_id) -> bool:
    """True only for the first booking of this NDR."""
    with lock, db:
        return db.execute("INSERT OR IGNORE INTO bookings VALUES (?)", (ndr_id,)).rowcount == 1


def release(ndr_id):
    _run("DELETE FROM bookings WHERE ndr_id=?", (ndr_id,))


def _hash(phone):
    return hashlib.sha256(phone.encode()).hexdigest()


def block_phone(phone_hash):
    _run("INSERT OR IGNORE INTO optouts VALUES (?)", (phone_hash,))


def is_blocked_hash(value):
    return bool(_run("SELECT 1 FROM optouts WHERE phone_hash=?", (value,)))


def is_blocked(phone):
    return is_blocked_hash(_hash(phone))


phone_hash = _hash
