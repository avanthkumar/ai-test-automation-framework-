"""M6 - Reporting. Writes the run log (JSON) and a simple HTML report that marks healed steps."""
import html
import json

from src.config import REPORT_DIR, RUN_LOG_FILE

COLORS = {"passed": "#d8f0d8", "healed": "#fff2c2", "needs-review": "#fde2c4", "failed": "#f6d0d0"}


def write_reports(runs, html_path=REPORT_DIR / "healing_report.html", json_path=RUN_LOG_FILE):
    """runs = list of {"name": str, "mode": str, "passed": bool, "events": [...]}"""
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(runs, indent=2))
    counts = {}
    for run in runs:
        for e in run["events"]:
            counts[e["status"]] = counts.get(e["status"], 0) + 1
    rows = []
    for run in runs:
        for e in run["events"]:
            conf = "" if e["confidence"] is None else f'{e["confidence"]:.2f}'
            rows.append(
                f'<tr style="background:{COLORS.get(e["status"], "#fff")}"><td>{html.escape(run["name"])}</td>'
                f'<td>{run["mode"]}</td><td>{html.escape(e["step"])}</td><td>{e["action"]}</td>'
                f'<td>{e["status"]}</td><td><code>{html.escape(e["locator"])}</code></td>'
                f'<td><code>{html.escape(e["new_locator"] or "")}</code></td><td>{conf}</td></tr>')
    summary = ", ".join(f"{k}: {v}" for k, v in sorted(counts.items()))
    html_path.write_text(f"""<!doctype html><meta charset="utf-8"><title>Healing report</title>
<style>body{{font-family:Times New Roman,serif;margin:2rem}}table{{border-collapse:collapse}}
td,th{{border:1px solid #888;padding:4px 8px;font-size:14px}}th{{background:#d9e2f3}}</style>
<h1>Self-healing test report</h1><p><b>Summary:</b> {summary}</p>
<p>Green = passed, yellow = healed automatically, orange = needs review, red = failed.</p>
<table><tr><th>Run</th><th>Mode</th><th>Step</th><th>Action</th><th>Status</th><th>Old locator</th><th>New locator</th><th>Confidence</th></tr>
{''.join(rows)}</table>""")
    return html_path
