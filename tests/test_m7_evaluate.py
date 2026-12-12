"""Integration test for M7: the whole evaluation must never make a wrong repair and must reduce failures."""
from src import m2_fingerprint_capture as m2
from src.m7_evaluation import evaluate_with_browser, summarize


def test_full_evaluation_is_safe_and_reduces_failures(browser, tmp_path, monkeypatch):
    monkeypatch.setattr(m2, "FINGERPRINT_FILE", tmp_path / "fp.json")
    runs, rows = evaluate_with_browser(browser)
    s = summarize(rows)
    assert s["wrong_heals"] == 0
    assert s["framework_failed_tests"] < s["baseline_failed_tests"]
    assert len(rows) == 7
