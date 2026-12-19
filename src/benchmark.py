"""Quantitative evaluation (Unit 6).   Run:  python -m src.benchmark

Measures, on the machine it runs on:
  * healing latency (candidate extraction + scoring) for pages with 10 ... 2000 elements   [NFR: <= 2 s]
  * memory used while scoring 2000 candidates
  * model size on disk and model load time
Results are printed as tables and saved to reports/benchmark.json and reports/latency_chart.png.
"""
import json
import platform
import statistics
import time
import tracemalloc

import psutil
from playwright.sync_api import sync_playwright

from src import m2_fingerprint_capture as m2
from src import m4_healing_engine as m4
from src.config import MODEL_FILE, REPORT_DIR
from src.training_data import _rand_el
import random

SIZES = [10, 50, 100, 500, 1000, 2000]


def wide_page_html(n):
    """A page with n buttons. Button 0 is the 'login' button we want to find again."""
    items = ['<button id="login-btn" class="btn btn-primary" data-truth="target" style="display:block;width:90px;height:30px">Log in</button>']
    for i in range(1, n):
        items.append(f'<button id="b{i}" class="c{i % 7} k{i % 5}" style="display:block;width:{80 + i % 40}px;height:30px">Item {i}</button>')
    return "<!doctype html><body>" + "".join(items) + "</body>"


def _median(xs):
    return round(statistics.median(xs), 4)


def bench_scoring(sizes=SIZES, reps=5):
    """Time rank() alone (no browser) for different numbers of candidates."""
    rng = random.Random(7)
    stored = {"tag": "button", "id": "login-btn", "name": "", "classes": ["btn", "btn-primary"], "text": "Log in",
              "xpath": "/html[1]/body[1]/button[1]", "x": 8, "y": 8, "w": 90, "h": 30, "parent_tag": "body", "parent_id": "",
              "type": "submit", "placeholder": "", "truth": ""}
    out = []
    for n in sizes:
        cands = []
        for i in range(n):
            el = _rand_el(rng); el["tag"] = "button"; el["type"] = "submit"; el["truth"] = ""
            cands.append(el)
        weighted_only, with_model = [], []
        for _ in range(reps):
            t = time.perf_counter(); m4.rank(stored, cands, use_model=False); weighted_only.append(time.perf_counter() - t)
            t = time.perf_counter(); m4.rank(stored, cands, use_model=True); with_model.append(time.perf_counter() - t)
        out.append({"elements": n, "weighted_only_s": _median(weighted_only), "with_model_s": _median(with_model)})
    return out


def bench_end_to_end(sizes=(10, 100, 500, 1000, 2000), reps=3):
    """Time the full healing work in a real browser: extract candidates + score them."""
    rows = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for n in sizes:
            extract, score = [], []
            for _ in range(reps):
                page = browser.new_page()
                page.set_content(wide_page_html(n))
                stored = m2.capture_element(page, "#login-btn")
                page.evaluate("document.getElementById('login-btn').id = 'submit-action'")   # the page changes
                t = time.perf_counter(); cands = m2.list_candidates(page, "button"); extract.append(time.perf_counter() - t)
                t = time.perf_counter(); ranked = m4.rank(stored, cands); score.append(time.perf_counter() - t)
                correct = ranked[0]["candidate"]["truth"] == "target"
                page.close()
            rows.append({"elements": n, "extract_s": _median(extract), "score_s": _median(score),
                         "total_s": round(_median(extract) + _median(score), 4), "correct": correct})
        browser.close()
    return rows


def bench_memory_and_model():
    proc = psutil.Process()
    m4._model_cache.clear()
    before = proc.memory_info().rss
    t = time.perf_counter(); m4.load_model(); load_s = time.perf_counter() - t
    after_load = proc.memory_info().rss
    rng = random.Random(3)
    cands = []
    for _ in range(2000):
        el = _rand_el(rng); el["tag"] = "button"; el["truth"] = ""; cands.append(el)
    stored = dict(cands[0])
    tracemalloc.start()
    m4.rank(stored, cands)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return {"model_file_mb": round(MODEL_FILE.stat().st_size / 1e6, 2), "model_load_s": round(load_s, 3),
            "process_mb_after_model_load": round(after_load / 1e6, 1),
            "peak_mb_scoring_2000": round(peak / 1e6, 1)}


def main(save=True, tag="after"):
    print("Machine:", platform.platform(), "| Python", platform.python_version(), "| CPUs", psutil.cpu_count())
    results = {"machine": {"platform": platform.platform(), "python": platform.python_version(), "cpus": psutil.cpu_count()}}
    print("\n1) Scoring time only (no browser), median of 5 runs")
    results["scoring"] = bench_scoring()
    for r in results["scoring"]:
        print(f"   {r['elements']:>5} candidates   weighted only {r['weighted_only_s']:>7.3f} s   with ML model {r['with_model_s']:>7.3f} s")
    print("\n2) Healing time in a real browser (extract + score), median of 3 runs")
    results["end_to_end"] = bench_end_to_end()
    for r in results["end_to_end"]:
        print(f"   {r['elements']:>5} elements     extract {r['extract_s']:>6.3f} s   score {r['score_s']:>6.3f} s   total {r['total_s']:>6.3f} s   correct match: {r['correct']}")
    print("\n3) Memory and model")
    results["memory"] = bench_memory_and_model()
    for k, v in results["memory"].items():
        print(f"   {k}: {v}")
    if save:
        REPORT_DIR.mkdir(parents=True, exist_ok=True)
        (REPORT_DIR / f"benchmark_{tag}.json").write_text(json.dumps(results, indent=2))
        print(f"\nSaved reports/benchmark_{tag}.json")
    return results


if __name__ == "__main__":
    import sys
    main(tag=sys.argv[1] if len(sys.argv) > 1 else "after")
