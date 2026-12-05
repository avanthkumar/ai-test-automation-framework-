from src.demo_pages import page_url
from src.m2_fingerprint_capture import capture_element, list_candidates


def test_fingerprint_has_expected_fields(browser):
    page = browser.new_page()
    page.goto(page_url("v1_original"))
    fp = capture_element(page, "#login-btn")
    assert fp["tag"] == "button" and fp["text"] == "Log in" and fp["id"] == "login-btn"
    assert fp["w"] > 0 and fp["h"] > 0 and fp["xpath"].startswith("/html")


def test_candidates_are_same_tag_and_visible(browser):
    page = browser.new_page()
    page.goto(page_url("v1_original"))
    candidates = list_candidates(page, "input")
    assert len(candidates) == 2 and all(c["tag"] == "input" for c in candidates)
