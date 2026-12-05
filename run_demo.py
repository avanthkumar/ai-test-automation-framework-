"""Guided demo of the initial version.   Usage:
    python run_demo.py                 run the whole demo in the terminal
    python run_demo.py --headed        also show the browser window (good for a video)
    python run_demo.py --pause         wait for Enter between steps
    python run_demo.py --evaluate-only run only the evaluation table (used by the CI pipeline)
"""
import argparse
import json

from playwright.sync_api import sync_playwright

from src.config import FINGERPRINT_FILE, REPORT_DIR, REVIEW_QUEUE_FILE
from src.demo_pages import make_demo_app
from src.m2_fingerprint_capture import FingerprintStore
from src.m6_reporting import write_reports
from src.m7_evaluation import evaluate, record_original, run_one, summarize


def say(text="", pause=False):
    print(text)
    if pause:
        input("   [press Enter to continue] ")


def show_events(run):
    for e in run["events"]:
        conf = "" if e["confidence"] is None else f"  confidence {e['confidence']:.2f}"
        extra = "" if not e["new_locator"] else f"  -> {e['new_locator']}"
        print(f"   - {e['step']:<13} {e['status'].upper():<13}{conf}{extra}")
    print("   RESULT:", "TEST PASSED" if run["passed"] else f"TEST FAILED ({run['error']})")


def print_table(rows):
    print(f"   {'page version':<20}{'broken':>7}  {'traditional':<12}{'framework':<12}{'repairs':>8}{'wrong':>7}")
    for r in rows:
        print(f"   {r['variant']:<20}{r['broken']:>7}  {'pass' if r['baseline_passed'] else 'FAIL':<12}"
              f"{'pass' if r['framework_passed'] else 'FAIL':<12}{r['heals']:>8}{r['wrong_heals']:>7}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--headed", action="store_true")
    ap.add_argument("--pause", action="store_true")
    ap.add_argument("--evaluate-only", action="store_true")
    a = ap.parse_args()

    if a.evaluate_only:
        runs, rows = evaluate()
        print_table(rows)
        print(json.dumps(summarize(rows), indent=2))
        print("Report:", write_reports(runs))
        return

    make_demo_app()
    store = FingerprintStore()
    for p in (REVIEW_QUEUE_FILE,):
        p.unlink(missing_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=not a.headed, slow_mo=700 if a.headed else 0)
        runs = []

        say("STEP 1 - Learn the original page (M1 runs the test, M2 saves fingerprints)", a.pause)
        r = record_original(browser, store); runs.append(r)
        show_events(r)
        say(f"   {len(store)} fingerprints saved in {FINGERPRINT_FILE.name}. Example (login button):")
        fp = store.get("login", "login_button")
        say("   " + json.dumps({k: fp[k] for k in ("tag", "id", "classes", "text", "x", "y")}))

        say("\nSTEP 2 - The developer renames the button id. Traditional test (no healing):", a.pause)
        r = run_one(browser, "v2_ids_renamed", "baseline", store); runs.append(r); show_events(r)

        say("\nSTEP 3 - Same changed page, now with the framework (M3 -> M4 -> M5):", a.pause)
        r = run_one(browser, "v2_ids_renamed", "heal", store); runs.append(r); show_events(r)

        say("\nSTEP 4 - Several changes at once (new ids, classes, text, wrapped fields):", a.pause)
        r = run_one(browser, "v7_combined", "heal", store); runs.append(r); show_events(r)
        say("   Low confidence is NOT repaired silently: it goes to the review queue:")
        if REVIEW_QUEUE_FILE.exists():
            say("   " + REVIEW_QUEUE_FILE.read_text().replace("\n", " "))

        say("\nSTEP 5 - Safety check: the login button is removed from the page:", a.pause)
        r = run_one(browser, "v8_button_removed", "heal", store); runs.append(r); show_events(r)
        browser.close()

    say("\nSTEP 6 - Evaluation across all page versions (M7):", a.pause)
    runs_all, rows = evaluate()
    print_table(rows)
    s = summarize(rows)
    say(f"\n   Heal rate {s['heal_rate']}  |  wrong repairs {s['wrong_heals']}  |  "
        f"failed tests: traditional {s['baseline_failed_tests']} vs framework {s['framework_failed_tests']}")
    say("   (Small demo page only - initial results, not the final evaluation.)")
    path = write_reports(runs_all)
    say(f"\nHTML report written to: {path}")


if __name__ == "__main__":
    main()
