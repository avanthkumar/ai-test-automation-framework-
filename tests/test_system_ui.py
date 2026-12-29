"""SYSTEM TESTS: the whole system, from the user's screen to the database, running as one.
A real browser drives the real dashboard, which talks to the real API process and its database."""
import sqlite3

from src import db
from tests.conftest import start_server, stop_server
from tests.live_helpers import call


def open_dashboard(browser, server):
    page = browser.new_page(viewport={"width": 1180, "height": 900})
    page.goto(server.url + "/")
    page.wait_for_selector("#variant option", state="attached")
    return page


def wait_status(page, starts_with, timeout=60000):
    page.wait_for_function(f"document.getElementById('status').textContent.startsWith({starts_with!r})", timeout=timeout)


def test_dashboard_loads_with_three_steps(browser, live_server):
    call(live_server.url, "POST", "/api/reset")
    page = open_dashboard(browser, live_server)
    assert "Self-Healing Test Dashboard" in page.inner_text("header")
    assert page.locator("section.card h2").first.inner_text().startswith("Step 1")
    assert page.locator("#variant option").count() == 7          # all changed page versions are listed


def test_user_journey_learn_fail_heal(browser, live_server, screens):
    call(live_server.url, "POST", "/api/reset")
    page = open_dashboard(browser, live_server)
    clicks = 0
    page.click("#btnRecord"); clicks += 1
    wait_status(page, "Done")
    assert "4 element fingerprints saved" in page.inner_text("#status")
    page.select_option("#variant", "v2_ids_renamed"); page.select_option("#mode", "baseline")
    page.click("#btnRun"); clicks += 1
    wait_status(page, "Test failed")
    assert "TEST FAILED" in page.inner_text("#events")
    page.locator("section.card").nth(4).screenshot(path=str(screens / "S1_traditional_fails.png"))
    page.select_option("#mode", "heal")
    page.click("#btnRun"); clicks += 1
    wait_status(page, "Test passed")
    assert "healed" in page.inner_text("#events").lower() and "TEST PASSED" in page.inner_text("#events")
    page.locator("section.card").nth(4).screenshot(path=str(screens / "S2_healing_passes.png"))
    assert clicks <= 3                                            # usability acceptance: three clicks to a healed result


def test_review_workflow_in_the_ui(browser, live_server, screens):
    call(live_server.url, "POST", "/api/reset")
    page = open_dashboard(browser, live_server)
    page.click("#btnRecord"); wait_status(page, "Done")
    page.select_option("#variant", "v7_combined"); page.select_option("#mode", "heal")
    page.click("#btnRun"); wait_status(page, "Test failed")
    page.wait_for_selector("#review button")                      # the table is drawn just after the status line
    assert page.locator("#review button", has_text="Approve").count() == 1
    page.locator("section.card").nth(5).screenshot(path=str(screens / "S3_review_queue.png"))
    page.click("#review button:has-text('Approve')")
    wait_status(page, "Review decision saved")
    _, queue = call(live_server.url, "GET", "/api/review")
    assert queue[0]["status"] == "approved"


def test_full_evaluation_in_the_ui(browser, live_server, screens):
    call(live_server.url, "POST", "/api/reset")
    page = open_dashboard(browser, live_server)
    page.click("#btnEval"); wait_status(page, "Evaluation finished", timeout=90000)
    tiles = page.inner_text("#tiles")
    assert "67%" in tiles and "0%" in tiles and "6" in tiles and "2" in tiles
    page.locator("section.card").nth(3).screenshot(path=str(screens / "S4_evaluation_summary.png"))
    page.screenshot(path=str(screens / "S5_full_dashboard.png"), full_page=True)


def test_ui_does_not_run_scripts_stored_in_the_database(browser, live_server):
    call(live_server.url, "POST", "/api/reset")
    run_id = db.save_run({"name": "x", "mode": "heal", "passed": False, "error": "<img src=x onerror=window.__xss=1>",
                          "events": [{"step": "<script>window.__xss=1</script>", "action": "click", "locator": "<b>#a</b>",
                                      "status": "failed", "new_locator": None, "confidence": None, "decision": None, "correct": None}]},
                         path=live_server.db)
    page = open_dashboard(browser, live_server)
    page.evaluate(f"showRun({run_id})")
    page.wait_for_selector("#events table")
    assert page.evaluate("window.__xss") is None
    assert "<script>" in page.inner_text("#events")            # shown as plain text, not executed


def test_data_survives_a_server_restart(tmp_path):
    first = start_server(tmp_path / "persist.db")
    try:
        assert call(first.url, "POST", "/api/record")[1]["fingerprints"] == 4
        call(first.url, "POST", "/api/run", {"variant": "v2_ids_renamed", "mode": "heal"})
    finally:
        stop_server(first)
    second = start_server(tmp_path / "persist.db")
    try:
        health = call(second.url, "GET", "/api/health")[1]
        runs = call(second.url, "GET", "/api/runs")[1]
        assert health["fingerprints"] == 4 and len(runs) == 2
    finally:
        stop_server(second)
    with sqlite3.connect(tmp_path / "persist.db") as c:
        assert c.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
