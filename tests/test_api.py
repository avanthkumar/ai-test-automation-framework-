"""Integration tests: UI <-> REST API <-> modules M1-M7 <-> database."""
import re
from contextlib import contextmanager

import pytest

from src import api, db


@pytest.fixture
def client(browser, monkeypatch):
    @contextmanager
    def shared_browser():          # reuse the browser that pytest already opened
        yield browser
    monkeypatch.setattr(api, "browser_session", shared_browser)
    app = api.create_app()
    app.testing = True
    return app.test_client()


def test_health_and_variants(client):
    assert client.get("/api/health").get_json()["status"] == "ok"
    assert "v2_ids_renamed" in client.get("/api/variants").get_json()


def test_dashboard_page_is_served(client):
    page = client.get("/")
    assert page.status_code == 200 and b"Self-Healing Test Dashboard" in page.data


def test_every_api_path_used_by_the_dashboard_exists(client):
    html = client.get("/").get_data(as_text=True)
    paths = set(re.findall(r'"(/api/[a-z/]+)', html))
    rules = [str(r) for r in client.application.url_map.iter_rules()]
    for path in paths:
        assert any(r == path or r.startswith(path.rstrip("/") + "/<") for r in rules), f"UI calls missing API {path}"


def test_run_rejects_bad_input(client):
    assert client.post("/api/run", json={"variant": "nope"}).status_code == 400
    assert client.post("/api/run", json={"variant": "v2_ids_renamed", "mode": "fly"}).status_code == 400
    assert client.get("/api/runs/999").status_code == 404
    assert client.post("/api/review/999", json={"decision": "maybe"}).status_code == 400
    assert client.post("/api/review/999", json={"decision": "approved"}).status_code == 404


def test_record_then_heal_and_baseline_flow(client):
    rec = client.post("/api/record").get_json()
    assert rec["passed"] and rec["fingerprints"] == 4                      # M1 -> M2 -> database
    base = client.post("/api/run", json={"variant": "v2_ids_renamed", "mode": "baseline"}).get_json()
    heal = client.post("/api/run", json={"variant": "v2_ids_renamed", "mode": "heal"}).get_json()
    assert base["passed"] is False and heal["passed"] is True
    assert any(e["status"] == "healed" for e in heal["events"])
    stored = client.get(f"/api/runs/{heal['id']}").get_json()              # database -> API
    assert stored["passed"] == 1 and len(stored["events"]) == len(heal["events"])


def test_review_item_is_created_and_can_be_decided(client):
    client.post("/api/record")
    client.post("/api/run", json={"variant": "v7_combined", "mode": "heal"})   # lowest-confidence page version
    items = client.get("/api/review").get_json()
    assert items and items[0]["status"] == "pending"
    ok = client.post(f"/api/review/{items[0]['id']}", json={"decision": "approved"}).get_json()
    assert ok["status"] == "approved"


def test_full_evaluation_through_the_api(client):
    result = client.post("/api/evaluate").get_json()
    assert result["summary"]["wrong_heals"] == 0 and len(result["rows"]) == 7
    assert client.get("/api/evaluation").get_json()["summary"] == result["summary"]
    assert len(client.get("/api/runs").get_json()) >= 15
