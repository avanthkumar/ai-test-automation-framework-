import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from types import SimpleNamespace

import pytest
from playwright.sync_api import sync_playwright

from src import db, m5_decision_review
from src.config import MODEL_FILE
from src.demo_pages import make_demo_app
from src.m2_fingerprint_capture import FingerprintStore


@pytest.fixture(scope="session", autouse=True)
def prepare():
    make_demo_app()
    if not MODEL_FILE.exists():
        from src import train_model
        train_model.main()


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


@pytest.fixture
def store(tmp_path):
    return FingerprintStore(tmp_path / "fingerprints.json")


@pytest.fixture(autouse=True)
def isolate_review_queue(tmp_path, monkeypatch):
    monkeypatch.setattr(m5_decision_review, "REVIEW_QUEUE_FILE", tmp_path / "review_queue.json")


@pytest.fixture(autouse=True)
def isolate_database(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_FILE", tmp_path / "test.db")


ROOT = Path(__file__).resolve().parent.parent


def start_server(db_path):
    """Start the real application (python -m src.api) as a separate process on a free port."""
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    env = dict(os.environ, DB_FILE=str(db_path), PORT=str(port))
    proc = subprocess.Popen([sys.executable, "-m", "src.api"], env=env, cwd=ROOT,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{port}"
    for _ in range(80):
        try:
            urllib.request.urlopen(url + "/api/health", timeout=1)
            return SimpleNamespace(url=url, pid=proc.pid, db=Path(db_path), proc=proc)
        except Exception:
            time.sleep(0.5)
    proc.kill()
    raise RuntimeError("server did not start")


def stop_server(server):
    server.proc.terminate()
    try:
        server.proc.wait(timeout=10)
    except Exception:
        server.proc.kill()


@pytest.fixture(scope="session")
def live_server(tmp_path_factory):
    server = start_server(tmp_path_factory.mktemp("live") / "live.db")
    yield server
    stop_server(server)


@pytest.fixture
def screens():
    """Folder where system tests save screenshots (reports/ is ignored by Git)."""
    folder = ROOT / "reports" / "system_test"
    folder.mkdir(parents=True, exist_ok=True)
    return folder
