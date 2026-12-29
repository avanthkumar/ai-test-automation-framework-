"""Robustness, security, and stability tests against the real running application."""
import psutil

from tests.live_helpers import call


def test_bad_input_is_rejected_with_clear_errors(live_server):
    b = live_server.url
    assert call(b, "POST", "/api/run", raw=b"this is not json")[0] == 400
    assert call(b, "POST", "/api/run", {"variant": "x" * 5000})[0] == 400
    assert call(b, "POST", "/api/run", {"variant": ["list"]})[0] == 400
    assert call(b, "GET", "/api/no-such-endpoint")[0] == 404
    assert call(b, "DELETE", "/api/runs")[0] == 405
    assert call(b, "GET", "/api/runs/abc")[0] == 404


def test_sql_injection_attempts_do_not_damage_the_database(live_server):
    b = live_server.url
    call(b, "POST", "/api/reset")
    call(b, "POST", "/api/record")
    evil = "v2'; DROP TABLE runs; --"
    assert call(b, "POST", "/api/run", {"variant": evil, "mode": "heal"})[0] == 400
    assert call(b, "POST", "/api/review/1", {"decision": "approved'; DROP TABLE review_queue; --"})[0] == 400
    assert call(b, "GET", "/api/runs")[0] == 200 and call(b, "GET", "/api/review")[0] == 200
    assert call(b, "GET", "/api/health")[1]["fingerprints"] == 4


def test_recording_is_only_allowed_on_the_original_page(live_server):
    """Learning from a changed page would overwrite the good fingerprints with wrong ones."""
    b = live_server.url
    call(b, "POST", "/api/reset")
    call(b, "POST", "/api/record")
    status, body = call(b, "POST", "/api/run", {"variant": "v7_combined", "mode": "record"})
    assert status == 400, body
    _, prints = call(b, "GET", "/api/fingerprints")
    assert prints["login:login_button"]["id"] == "login-btn"      # the original fingerprint is unchanged


def test_the_same_uncertain_repair_is_not_queued_twice(live_server):
    b = live_server.url
    call(b, "POST", "/api/reset")
    call(b, "POST", "/api/record")
    for _ in range(3):
        call(b, "POST", "/api/run", {"variant": "v7_combined", "mode": "heal"})
    _, queue = call(b, "GET", "/api/review")
    assert len(queue) == 1


def test_stability_three_evaluations_in_a_row_give_identical_results(live_server):
    b = live_server.url
    call(b, "POST", "/api/reset")
    proc = psutil.Process(live_server.pid)
    before = proc.memory_info().rss
    summaries = [call(b, "POST", "/api/evaluate")[1]["summary"] for _ in range(3)]
    after = proc.memory_info().rss
    assert summaries[0] == summaries[1] == summaries[2]
    assert (after - before) / 1e6 < 150, "memory grew too much"
    assert call(b, "GET", "/api/health")[1]["status"] == "ok"
