"""Backend service (REST API) that connects the dashboard (UI), the modules M1-M7 and the database.

Run:  python -m src.api      then open  http://127.0.0.1:8000
"""
from contextlib import contextmanager

from flask import Flask, jsonify, request, send_from_directory
from playwright.sync_api import sync_playwright

from src import __version__, db
from src.config import HOST, MODEL_FILE, PORT, UI_DIR
from src.demo_pages import VARIANTS, make_demo_app
from src.m6_reporting import write_reports
from src.m7_evaluation import evaluate_with_browser, record_original, run_one, summarize

RUN_MODES = ("baseline", "heal")      # "record" is only allowed through /api/record, on the original page


@contextmanager
def browser_session():
    """Open one headless browser for the length of a request."""
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            yield browser
        finally:
            browser.close()


def ensure_ready():
    """Create the demo pages and the matching model if they do not exist yet."""
    make_demo_app()
    if not MODEL_FILE.exists():
        from src import train_model
        train_model.main()


def create_app():
    app = Flask(__name__)

    @app.get("/")
    def dashboard():
        return send_from_directory(UI_DIR, "dashboard.html")

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "version": __version__, "fingerprints": len(db.SqliteStore()), "model_ready": MODEL_FILE.exists()})

    @app.get("/api/variants")
    def variants():
        return jsonify(list(VARIANTS))

    @app.post("/api/record")
    def record():
        """Learn the original page: M1 runs the test, M2 saves fingerprints to the database."""
        store = db.SqliteStore()
        with browser_session() as browser:
            run = record_original(browser, store)
        run["id"] = db.save_run(run)
        return jsonify({"run_id": run["id"], "passed": run["passed"], "fingerprints": len(store)})

    @app.post("/api/run")
    def run_test():
        """Run the login test on one page version. Body: {"variant": "...", "mode": "baseline|heal"}"""
        body = request.get_json(silent=True)
        body = body if isinstance(body, dict) else {}
        variant, mode = body.get("variant"), body.get("mode", "heal")
        if not isinstance(variant, str) or variant not in VARIANTS:
            return jsonify({"error": "unknown variant", "valid": list(VARIANTS)}), 400
        if not isinstance(mode, str) or mode not in RUN_MODES:
            return jsonify({"error": "unknown mode", "valid": list(RUN_MODES)}), 400
        with browser_session() as browser:
            run = run_one(browser, variant, mode, db.SqliteStore())
        run["id"] = db.save_run(run)
        return jsonify(run)

    @app.post("/api/evaluate")
    def evaluate():
        """Run every page version with and without healing (M7) and save the results."""
        store = db.SqliteStore()
        with browser_session() as browser:
            runs, rows = evaluate_with_browser(browser, store=store)
        for run in runs:
            run["id"] = db.save_run(run)
        summary = summarize(rows)
        db.save_evaluation(summary, rows)
        write_reports(runs)
        return jsonify({"summary": summary, "rows": rows})

    @app.get("/api/evaluation")
    def latest_evaluation():
        return jsonify(db.latest_evaluation() or {})

    @app.get("/api/runs")
    def runs():
        return jsonify(db.list_runs())

    @app.get("/api/runs/<int:run_id>")
    def one_run(run_id):
        run = db.get_run(run_id)
        return (jsonify(run), 200) if run else (jsonify({"error": "run not found"}), 404)

    @app.get("/api/fingerprints")
    def fingerprints():
        return jsonify(db.SqliteStore().all())

    @app.get("/api/review")
    def review():
        return jsonify(db.list_review())

    @app.post("/api/review/<int:review_id>")
    def decide(review_id):
        body = request.get_json(silent=True)
        decision = body.get("decision") if isinstance(body, dict) else None
        if not isinstance(decision, str) or decision not in ("approved", "rejected"):
            return jsonify({"error": "decision must be 'approved' or 'rejected'"}), 400
        if not db.decide_review(review_id, decision):
            return jsonify({"error": "review item not found"}), 404
        return jsonify({"id": review_id, "status": decision})

    @app.post("/api/reset")
    def reset():
        db.reset_results()
        return jsonify({"status": "results cleared"})

    return app


if __name__ == "__main__":
    ensure_ready()
    create_app().run(host=HOST, port=PORT, threaded=False)
