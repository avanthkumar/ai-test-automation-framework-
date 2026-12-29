"""Unit tests for M5 review queue and the exact threshold edges."""
import json

from src.m5_decision_review import add_to_review_queue, decide


def test_queue_file_is_created_and_appended(tmp_path):
    path = tmp_path / "queue.json"
    add_to_review_queue({"step": "login_button", "confidence": 0.78}, path)
    add_to_review_queue({"step": "username", "confidence": 0.61}, path)
    items = json.loads(path.read_text())
    assert [i["step"] for i in items] == ["login_button", "username"]


def test_decide_with_custom_thresholds():
    assert decide(0.70, auto=0.9, review=0.6) == "review"
    assert decide(0.95, auto=0.9, review=0.6) == "auto-heal"
    assert decide(0.10, auto=0.9, review=0.6) == "fail"


def test_threshold_above_one_switches_off_automatic_repairs():
    """Emergency measure from the maintenance plan: AUTO_HEAL_THRESHOLD=1.01 sends everything to review."""
    assert decide(1.0, auto=1.01, review=0.5) == "review"
    assert decide(0.99, auto=1.01, review=0.5) == "review"
