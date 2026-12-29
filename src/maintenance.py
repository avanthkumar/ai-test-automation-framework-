"""Maintenance tools for the deployed system (see docs/MAINTENANCE.md).

  python -m src.maintenance check                  database integrity and row counts
  python -m src.maintenance backup --to backups    safe copy of the database
  python -m src.maintenance prune --days 90        delete runs and events older than 90 days
  python -m src.maintenance stale --days 60        list fingerprints not updated for 60 days
"""
import argparse
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

from src import db


def _cutoff(days):
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat(timespec="seconds")


def integrity_check(path=None):
    """Return {'ok': bool, 'tables': {table: row count}}."""
    with db.connect(path) as c:
        ok = c.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        counts = {t: c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                  for t in ("fingerprints", "runs", "events", "review_queue", "evaluations")}
    return {"ok": ok, "tables": counts}


def backup_db(dest_dir, path=None):
    """Copy the database with SQLite's backup function (safe even while the application is running)."""
    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / f"healing_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
    with db.connect(path) as source, sqlite3.connect(dest) as target:
        source.backup(target)
    return dest


def prune_runs(days, path=None):
    """Delete runs (and their events) older than the given number of days. Returns the number of runs deleted."""
    with db.connect(path) as c:
        old = [r["id"] for r in c.execute("SELECT id FROM runs WHERE created_at < ?", (_cutoff(days),))]
        for run_id in old:
            c.execute("DELETE FROM events WHERE run_id = ?", (run_id,))
            c.execute("DELETE FROM runs WHERE id = ?", (run_id,))
    return len(old)


def stale_fingerprints(days, path=None):
    """Keys of fingerprints that have not been refreshed for the given number of days."""
    with db.connect(path) as c:
        return [r["key"] for r in c.execute("SELECT key FROM fingerprints WHERE updated_at < ? ORDER BY key", (_cutoff(days),))]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    b = sub.add_parser("backup"); b.add_argument("--to", default="backups")
    r = sub.add_parser("prune"); r.add_argument("--days", type=int, default=90)
    s = sub.add_parser("stale"); s.add_argument("--days", type=int, default=60)
    a = p.parse_args(argv)
    if a.cmd == "check":
        print(integrity_check())
    elif a.cmd == "backup":
        print("Backup written to", backup_db(a.to))
    elif a.cmd == "prune":
        print("Runs deleted:", prune_runs(a.days))
    else:
        keys = stale_fingerprints(a.days)
        print(f"{len(keys)} stale fingerprints:", ", ".join(keys) or "none")


if __name__ == "__main__":
    main()
