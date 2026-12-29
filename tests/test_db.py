"""Unit tests for the SQLite database layer (no browser needed)."""
from src import db


def _run(passed=True):
    return {"name": "v2_ids_renamed", "mode": "heal", "passed": passed, "error": None if passed else "boom",
            "events": [{"step": "login_button", "action": "click", "locator": "#login-btn", "status": "healed",
                        "new_locator": "xpath=/html[1]", "confidence": 0.9, "decision": "auto-heal", "correct": True},
                       {"step": "username", "action": "fill", "locator": "#u", "status": "passed", "new_locator": None,
                        "confidence": None, "decision": None, "correct": None}]}


def test_fingerprint_store_roundtrip_and_count():
    store = db.SqliteStore()
    assert len(store) == 0 and store.get("login", "x") is None
    store.save_fingerprint("login", "login_button", {"tag": "button"})
    store.save_fingerprint("login", "login_button", {"tag": "button", "id": "new"})   # same key is replaced
    assert len(store) == 1 and store.get("login", "login_button")["id"] == "new"
    assert "login:login_button" in store.all()


def test_save_and_read_run_with_events():
    run_id = db.save_run(_run())
    run = db.get_run(run_id)
    assert run["name"] == "v2_ids_renamed" and run["passed"] == 1 and len(run["events"]) == 2
    assert run["events"][0]["confidence"] == 0.9 and run["events"][0]["correct"] == 1 and run["events"][1]["correct"] is None
    assert db.list_runs()[0]["id"] == run_id and db.get_run(9999) is None


def test_review_queue_workflow():
    db.add_review({"step": "login_button", "old_locator": "#login-btn", "suggested": "xpath=/html[1]", "confidence": 0.78})
    item = db.list_review()[0]
    assert item["status"] == "pending"
    assert db.decide_review(item["id"], "approved") is True
    assert db.list_review()[0]["status"] == "approved"
    assert db.decide_review(12345, "rejected") is False


def test_evaluation_and_reset():
    assert db.latest_evaluation() is None
    db.save_evaluation({"heal_rate": 0.67}, [{"variant": "a"}])
    assert db.latest_evaluation()["summary"]["heal_rate"] == 0.67
    db.save_run(_run()); db.SqliteStore().save_fingerprint("login", "a", {"tag": "a"})
    db.reset_results()
    assert db.list_runs() == [] and db.latest_evaluation() is None
    assert len(db.SqliteStore()) == 1          # fingerprints are kept


def test_the_same_pending_review_item_is_stored_only_once():
    item = {"step": "login_button", "old_locator": "#login-btn", "suggested": "xpath=/html[1]", "confidence": 0.70}
    first = db.add_review(item)
    second = db.add_review({**item, "confidence": 0.78})
    assert first == second and len(db.list_review()) == 1 and db.list_review()[0]["confidence"] == 0.78
    db.decide_review(first, "rejected")
    db.add_review(item)                                  # a decided item does not block a new request
    assert len(db.list_review()) == 2
