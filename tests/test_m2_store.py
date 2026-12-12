"""Unit tests for the fingerprint repository (D1). No browser needed (white-box: file handling)."""
from src.m2_fingerprint_capture import FingerprintStore


def test_save_and_get_roundtrip(tmp_path):
    store = FingerprintStore(tmp_path / "fp.json")
    store.save_fingerprint("login", "login_button", {"tag": "button", "id": "login-btn"})
    assert store.get("login", "login_button")["id"] == "login-btn"


def test_store_persists_to_disk(tmp_path):
    path = tmp_path / "fp.json"
    FingerprintStore(path).save_fingerprint("login", "username", {"tag": "input"})
    assert FingerprintStore(path).get("login", "username")["tag"] == "input"   # a new object reads the file


def test_missing_fingerprint_returns_none(tmp_path):
    assert FingerprintStore(tmp_path / "none.json").get("login", "nothing") is None
