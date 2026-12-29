"""Unit tests for the maintenance tools (preventive and corrective maintenance support)."""
import sqlite3

from src import db, maintenance


def _run(name="v2"):
    return {"name": name, "mode": "heal", "passed": True, "error": None,
            "events": [{"step": "a", "action": "click", "locator": "#a", "status": "passed", "new_locator": None,
                        "confidence": None, "decision": None, "correct": None}]}


def _age(table, column, days, where="1=1"):
    old = "2020-01-01T00:00:00+00:00" if days else None
    with db.connect() as c:
        c.execute(f"UPDATE {table} SET {column} = ? WHERE {where}", (old,))


def test_integrity_check_reports_counts():
    db.save_run(_run())
    result = maintenance.integrity_check()
    assert result["ok"] is True and result["tables"]["runs"] == 1 and result["tables"]["events"] == 1


def test_backup_creates_a_readable_copy(tmp_path):
    db.save_run(_run()); db.SqliteStore().save_fingerprint("login", "a", {"tag": "a"})
    copy = maintenance.backup_db(tmp_path / "backups")
    with sqlite3.connect(copy) as c:
        assert c.execute("SELECT COUNT(*) FROM runs").fetchone()[0] == 1
        assert c.execute("SELECT COUNT(*) FROM fingerprints").fetchone()[0] == 1


def test_prune_removes_only_old_runs_and_their_events():
    old_id = db.save_run(_run("old")); db.save_run(_run("new"))
    _age("runs", "created_at", 1, where=f"id = {old_id}")
    assert maintenance.prune_runs(days=90) == 1
    names = [r["name"] for r in db.list_runs()]
    assert names == ["new"]
    with db.connect() as c:
        assert c.execute("SELECT COUNT(*) FROM events WHERE run_id = ?", (old_id,)).fetchone()[0] == 0


def test_stale_fingerprints_are_listed():
    store = db.SqliteStore()
    store.save_fingerprint("login", "old_one", {"tag": "a"}); store.save_fingerprint("login", "fresh_one", {"tag": "b"})
    _age("fingerprints", "updated_at", 1, where="key = 'login:old_one'")
    assert maintenance.stale_fingerprints(days=60) == ["login:old_one"]


def test_command_line_interface(capsys, tmp_path):
    maintenance.main(["check"])
    maintenance.main(["backup", "--to", str(tmp_path / "b")])
    maintenance.main(["stale", "--days", "30"])
    out = capsys.readouterr().out
    assert "'ok': True" in out and "Backup written" in out and "0 stale" in out
