"""SQLite database for the integrated system (D1 fingerprints + D2 results, healing log and review queue).

Uses only Python's built-in sqlite3 module, so nothing extra has to be installed.
"""
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from src.config import DB_FILE

SCHEMA = """
CREATE TABLE IF NOT EXISTS fingerprints (key TEXT PRIMARY KEY, data TEXT NOT NULL, updated_at TEXT);
CREATE TABLE IF NOT EXISTS runs (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, mode TEXT, passed INTEGER, error TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY AUTOINCREMENT, run_id INTEGER, step TEXT, action TEXT, locator TEXT,
    status TEXT, new_locator TEXT, confidence REAL, decision TEXT, correct INTEGER);
CREATE TABLE IF NOT EXISTS review_queue (id INTEGER PRIMARY KEY AUTOINCREMENT, step TEXT, old_locator TEXT, suggested TEXT,
    confidence REAL, status TEXT DEFAULT 'pending', created_at TEXT);
CREATE TABLE IF NOT EXISTS evaluations (id INTEGER PRIMARY KEY AUTOINCREMENT, summary TEXT, rows TEXT, created_at TEXT);
"""


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect(path=None):
    path = Path(path or DB_FILE)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


class SqliteStore:
    """Same methods as FingerprintStore (M2), but saves fingerprints in the database."""

    def __init__(self, path=None):
        self.path = path

    def save_fingerprint(self, scope, name, fp):
        with connect(self.path) as c:
            c.execute("INSERT OR REPLACE INTO fingerprints (key, data, updated_at) VALUES (?, ?, ?)",
                      (f"{scope}:{name}", json.dumps(fp), _now()))

    def get(self, scope, name):
        with connect(self.path) as c:
            row = c.execute("SELECT data FROM fingerprints WHERE key = ?", (f"{scope}:{name}",)).fetchone()
        return json.loads(row["data"]) if row else None

    def all(self):
        with connect(self.path) as c:
            return {r["key"]: json.loads(r["data"]) for r in c.execute("SELECT key, data FROM fingerprints ORDER BY key")}

    def __len__(self):
        with connect(self.path) as c:
            return c.execute("SELECT COUNT(*) FROM fingerprints").fetchone()[0]


def save_run(run, path=None):
    """Save one test run and all its step events. Returns the new run id."""
    with connect(path) as c:
        cur = c.execute("INSERT INTO runs (name, mode, passed, error, created_at) VALUES (?, ?, ?, ?, ?)",
                        (run["name"], run["mode"], int(run["passed"]), run.get("error"), _now()))
        run_id = cur.lastrowid
        for e in run["events"]:
            c.execute("INSERT INTO events (run_id, step, action, locator, status, new_locator, confidence, decision, correct) "
                      "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                      (run_id, e["step"], e["action"], e["locator"], e["status"], e["new_locator"], e["confidence"],
                       e["decision"], None if e["correct"] is None else int(e["correct"])))
    return run_id


def list_runs(limit=50, path=None):
    with connect(path) as c:
        rows = c.execute("SELECT * FROM runs ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]


def get_run(run_id, path=None):
    with connect(path) as c:
        run = c.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
        if run is None:
            return None
        events = c.execute("SELECT * FROM events WHERE run_id = ? ORDER BY id", (run_id,)).fetchall()
    return {**dict(run), "events": [dict(e) for e in events]}


def add_review(item, path=None):
    """Queue an uncertain repair. The same pending repair is stored only once (its confidence and time are updated)."""
    with connect(path) as c:
        row = c.execute("SELECT id FROM review_queue WHERE step = ? AND old_locator = ? AND suggested = ? AND status = 'pending'",
                        (item["step"], item["old_locator"], item["suggested"])).fetchone()
        if row:
            c.execute("UPDATE review_queue SET confidence = ?, created_at = ? WHERE id = ?", (item["confidence"], _now(), row["id"]))
            return row["id"]
        cur = c.execute("INSERT INTO review_queue (step, old_locator, suggested, confidence, created_at) VALUES (?, ?, ?, ?, ?)",
                        (item["step"], item["old_locator"], item["suggested"], item["confidence"], _now()))
        return cur.lastrowid


def list_review(path=None):
    with connect(path) as c:
        return [dict(r) for r in c.execute("SELECT * FROM review_queue ORDER BY id DESC").fetchall()]


def decide_review(review_id, decision, path=None):
    """decision is 'approved' or 'rejected'. Returns False if the item does not exist."""
    with connect(path) as c:
        cur = c.execute("UPDATE review_queue SET status = ? WHERE id = ?", (decision, review_id))
        return cur.rowcount == 1


def save_evaluation(summary, rows, path=None):
    with connect(path) as c:
        c.execute("INSERT INTO evaluations (summary, rows, created_at) VALUES (?, ?, ?)",
                  (json.dumps(summary), json.dumps(rows), _now()))


def latest_evaluation(path=None):
    with connect(path) as c:
        row = c.execute("SELECT * FROM evaluations ORDER BY id DESC LIMIT 1").fetchone()
    return None if row is None else {"summary": json.loads(row["summary"]), "rows": json.loads(row["rows"]), "created_at": row["created_at"]}


def reset_results(path=None):
    """Delete runs, events, review items and evaluations (fingerprints are kept)."""
    with connect(path) as c:
        for table in ("events", "runs", "review_queue", "evaluations"):
            c.execute(f"DELETE FROM {table}")
