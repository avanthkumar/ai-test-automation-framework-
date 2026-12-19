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
