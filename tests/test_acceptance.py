"""ACCEPTANCE TESTS: does the finished system do what the requirements (FR1-FR8, NFRs) say?
Each test uses the real application, started as a separate process, and talks to it like a user would."""
import re
import time
from pathlib import Path

from src import benchmark
from src import m2_fingerprint_capture as m2
from src import m4_healing_engine as m4
from tests.live_helpers import call

ROOT = Path(__file__).resolve().parent.parent


def fresh(live_server):
    call(live_server.url, "POST", "/api/reset")
    return live_server.url


def test_FR1_runs_web_tests_automatically_in_a_browser(live_server):
    base = fresh(live_server)
    call(base, "POST", "/api/record")
    status, run = call(base, "POST", "/api/run", {"variant": "v1_original", "mode": "baseline"})
    assert status == 200 and run["passed"] is True and len(run["events"]) == 4


def test_FR2_saves_a_fingerprint_for_every_element_used(live_server):
    base = fresh(live_server)
    status, rec = call(base, "POST", "/api/record")
    assert rec["fingerprints"] == 4
    _, prints = call(base, "GET", "/api/fingerprints")
    assert {k.split(":")[1] for k in prints} == {"username", "password", "login_button", "forgot"}


def test_FR3_detects_a_missing_element(live_server):
    base = fresh(live_server)
    call(base, "POST", "/api/record")
    _, run = call(base, "POST", "/api/run", {"variant": "v2_ids_renamed", "mode": "baseline"})
    assert run["passed"] is False and "not found" in run["error"]


def test_FR4_scores_candidates_and_reports_confidence(live_server):
    base = fresh(live_server)
    call(base, "POST", "/api/record")
    _, run = call(base, "POST", "/api/run", {"variant": "v2_ids_renamed", "mode": "heal"})
    healed = [e for e in run["events"] if e["status"] == "healed"][0]
    assert 0.0 <= healed["confidence"] <= 1.0 and healed["new_locator"].startswith("xpath=")


def test_FR5_repairs_automatically_when_confidence_is_high(live_server):
    base = fresh(live_server)
    call(base, "POST", "/api/record")
    _, run = call(base, "POST", "/api/run", {"variant": "v2_ids_renamed", "mode": "heal"})
    healed = [e for e in run["events"] if e["status"] == "healed"][0]
    assert healed["confidence"] >= 0.80 and run["passed"] is True


def test_FR6_uncertain_repairs_go_to_review_and_are_never_applied_silently(live_server):
    base = fresh(live_server)
    call(base, "POST", "/api/record")
    _, run = call(base, "POST", "/api/run", {"variant": "v7_combined", "mode": "heal"})
    review = [e for e in run["events"] if e["status"] == "needs-review"]
    assert review and run["passed"] is False
    assert 0.50 <= review[0]["confidence"] < 0.80
    _, queue = call(base, "GET", "/api/review")
    assert len(queue) == 1 and queue[0]["status"] == "pending"


def test_FR6_a_removed_element_is_not_healed(live_server):
    base = fresh(live_server)
    call(base, "POST", "/api/record")
    _, run = call(base, "POST", "/api/run", {"variant": "v8_button_removed", "mode": "heal"})
    assert run["passed"] is False and not [e for e in run["events"] if e["status"] == "healed"]


def test_FR7_report_lists_passed_failed_and_healed_steps(live_server):
    base = fresh(live_server)
    status, result = call(base, "POST", "/api/evaluate")
    assert status == 200
    report = (ROOT / "reports" / "healing_report.html").read_text()
    assert "healed" in report and "passed" in report and "failed" in report
    assert "Confidence" in report


def test_FR8_evaluation_compares_with_the_traditional_baseline(live_server):
    base = fresh(live_server)
    _, result = call(base, "POST", "/api/evaluate")
    s = result["summary"]
    assert s["baseline_failed_tests"] > s["framework_failed_tests"]
    assert {"heal_rate", "false_heal_rate", "failure_reduction"} <= set(s)


def test_NFR_reliability_false_heal_rate_is_at_most_10_percent(live_server):
    base = fresh(live_server)
    _, result = call(base, "POST", "/api/evaluate")
    assert result["summary"]["false_heal_rate"] <= 0.10


def test_NFR_performance_healing_2000_elements_takes_under_2_seconds(browser):
    page = browser.new_page()
    page.set_content(benchmark.wide_page_html(2000))
    stored = m2.capture_element(page, "#login-btn")
    page.evaluate("document.getElementById('login-btn').id = 'submit-action'")
    start = time.perf_counter()
    ranked = m4.rank(stored, m2.list_candidates(page, "button"))
    elapsed = time.perf_counter() - start
    assert ranked[0]["candidate"]["truth"] == "target" and elapsed < 2.0, f"{elapsed:.2f}s"


def test_NFR_security_no_real_secrets_are_stored_in_the_source_code():
    patterns = [r"AKIA[0-9A-Z]{16}", r"-----BEGIN [A-Z ]*PRIVATE KEY-----", r"ghp_[A-Za-z0-9]{30,}", r"xox[baprs]-[A-Za-z0-9-]{10,}"]
    files = [p for folder in ("src", "tests", "ui") for p in (ROOT / folder).rglob("*") if p.suffix in (".py", ".html", ".js")]
    files += [ROOT / n for n in ("README.md", "Dockerfile", ".env.example", "requirements.txt")]
    for path in files:
        text = path.read_text(errors="ignore")
        for pat in patterns:
            if path.name != "test_acceptance.py":
                assert not re.search(pat, text), f"possible secret in {path}"


def test_NFR_security_default_address_is_local_only():
    from src import config
    assert config.HOST == "127.0.0.1"


def test_NFR_maintainability_settings_come_from_environment_variables():
    text = (ROOT / "src" / "config.py").read_text()
    for name in ("DB_FILE", "HOST", "PORT", "AUTO_HEAL_THRESHOLD", "REVIEW_THRESHOLD", "STEP_TIMEOUT_MS"):
        assert f'os.getenv("{name}"' in text
