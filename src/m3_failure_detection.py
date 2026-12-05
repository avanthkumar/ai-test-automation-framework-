"""M3 - Failure Detection.

Finds an element using its locator. If the element cannot be found, a LocatorFailure is raised.
Only "element not found" problems are treated as locator failures. Other errors (for example a
wrong text in an assertion) are real test failures and are NOT healed.
"""
from playwright.sync_api import TimeoutError as PlaywrightTimeout

from src.config import STEP_TIMEOUT_MS


class LocatorFailure(Exception):
    def __init__(self, name, selector):
        super().__init__(f"Element '{name}' not found with locator '{selector}'")
        self.name = name
        self.selector = selector


def locate(page, name, selector, timeout_ms=STEP_TIMEOUT_MS):
    """Return a visible Playwright locator, or raise LocatorFailure."""
    loc = page.locator(selector).first
    try:
        loc.wait_for(state="visible", timeout=timeout_ms)
    except PlaywrightTimeout:
        raise LocatorFailure(name, selector)
    return loc
