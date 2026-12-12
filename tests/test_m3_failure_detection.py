"""Unit tests for M3. A tiny page is created in memory, so no demo file is needed (black-box)."""
import pytest

from src.m3_failure_detection import LocatorFailure, locate


def test_locate_finds_existing_element(browser):
    page = browser.new_page()
    page.set_content("<button id='go'>Go</button>")
    assert locate(page, "go_button", "#go", timeout_ms=500).inner_text() == "Go"


def test_locate_raises_locator_failure_for_missing_element(browser):
    page = browser.new_page()
    page.set_content("<button id='go'>Go</button>")
    with pytest.raises(LocatorFailure) as info:
        locate(page, "login_button", "#login-btn", timeout_ms=300)
    assert "login_button" in str(info.value) and "#login-btn" in str(info.value)


def test_hidden_element_counts_as_not_found(browser):
    page = browser.new_page()
    page.set_content("<button id='go' style='display:none'>Go</button>")
    with pytest.raises(LocatorFailure):
        locate(page, "go_button", "#go", timeout_ms=300)
