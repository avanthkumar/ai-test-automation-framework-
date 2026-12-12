"""Unit tests for M6 (reports) and M7 (summary maths)."""
import json

from src.m6_reporting import write_reports
from src.m7_evaluation import summarize


def _event(status, conf=None):
    return {"step": "login_button", "action": "click", "locator": "#login-btn", "status": status,
            "new_locator": "xpath=/html[1]" if status == "healed" else None, "confidence": conf,
            "decision": None, "correct": None}


def test_report_files_are_written_with_counts(tmp_path):
    runs = [{"name": "v2", "mode": "heal", "passed": True, "events": [_event("passed"), _event("healed", 0.9)]}]
    html_path = write_reports(runs, html_path=tmp_path / "r.html", json_path=tmp_path / "r.json")
    text = html_path.read_text()
    assert "healed: 1" in text and "passed: 1" in text
    assert json.loads((tmp_path / "r.json").read_text())[0]["name"] == "v2"


def test_summarize_computes_rates():
    rows = [{"variant": "a", "broken": 2, "baseline_passed": False, "framework_passed": True, "heals": 2, "correct_heals": 2, "wrong_heals": 0},
            {"variant": "b", "broken": 2, "baseline_passed": False, "framework_passed": False, "heals": 1, "correct_heals": 0, "wrong_heals": 1}]
    s = summarize(rows)
    assert s["heal_rate"] == 0.5 and s["false_heal_rate"] == 0.33 and s["failure_reduction"] == 0.5


def test_summarize_handles_nothing_broken():
    s = summarize([{"variant": "a", "broken": 0, "baseline_passed": True, "framework_passed": True, "heals": 0, "correct_heals": 0, "wrong_heals": 0}])
    assert s["heal_rate"] is None and s["failure_reduction"] is None and s["false_heal_rate"] == 0.0
