"""M7 - Evaluation.

Runs the same login test on every changed version of the demo page, twice:
  baseline = fixed locators, no healing (traditional automation)
  heal     = the framework
and counts failures, repairs and wrong repairs.
"""
from playwright.sync_api import sync_playwright

from src.demo_pages import VARIANTS, make_demo_app, page_url
from src.login_flow import LOCATORS, login_flow
from src.m1_test_execution import SelfHealingPage, StepFailed
from src.m2_fingerprint_capture import FingerprintStore


def run_one(browser, variant, mode, store, use_model=True, slow_mo=0):
    page = browser.new_page()
    page.goto(page_url(variant))
    h = SelfHealingPage(page, mode=mode, store=store, use_model=use_model)
    try:
        login_flow(h)
        passed, error = True, None
    except (StepFailed, AssertionError) as e:
        passed, error = False, str(e)
    page.close()
    return {"name": variant, "mode": mode, "passed": passed, "error": error, "events": h.events}


def record_original(browser, store):
    return run_one(browser, "v1_original", "record", store)


def count_broken_locators(browser, variant):
    page = browser.new_page()
    page.goto(page_url(variant))
    broken = sum(1 for sel in LOCATORS.values() if page.locator(sel).count() == 0)
    page.close()
    return broken


def evaluate_with_browser(browser, use_model=True, store=None):
    """Run every changed page version with and without healing, using an already open browser."""
    make_demo_app()
    store = store if store is not None else FingerprintStore()
    runs, rows = [record_original(browser, store)], []
    for variant in VARIANTS:
        if variant == "v1_original":
            continue
        base = run_one(browser, variant, "baseline", store)
        heal = run_one(browser, variant, "heal", store, use_model=use_model)
        runs += [base, heal]
        healed = [e for e in heal["events"] if e["status"] == "healed"]
        rows.append({"variant": variant, "broken": count_broken_locators(browser, variant),
                     "baseline_passed": base["passed"], "framework_passed": heal["passed"],
                     "heals": len(healed), "correct_heals": sum(1 for e in healed if e["correct"]),
                     "wrong_heals": sum(1 for e in healed if e["correct"] is False)})
    return runs, rows


def evaluate(headed=False, use_model=True):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=not headed)
        try:
            return evaluate_with_browser(browser, use_model)
        finally:
            browser.close()


def summarize(rows):
    # Only variants where something actually changed for the locators count as "broken" cases.
    broken_total = sum(r["broken"] for r in rows)
    heals = sum(r["heals"] for r in rows)
    correct = sum(r["correct_heals"] for r in rows)
    wrong = sum(r["wrong_heals"] for r in rows)
    base_fail = sum(1 for r in rows if not r["baseline_passed"])
    fw_fail = sum(1 for r in rows if not r["framework_passed"])
    return {"variants": len(rows), "broken_locators": broken_total, "correct_heals": correct, "wrong_heals": wrong,
            "heal_rate": round(correct / broken_total, 2) if broken_total else None,
            "false_heal_rate": round(wrong / heals, 2) if heals else 0.0,
            "baseline_failed_tests": base_fail, "framework_failed_tests": fw_fail,
            "failure_reduction": round((base_fail - fw_fail) / base_fail, 2) if base_fail else None}
