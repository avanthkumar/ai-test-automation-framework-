# AI-Powered Test Automation Framework for Web Applications

MSIT 5910 Capstone Project - initial version (Unit 3).

When a developer changes a web page, automated tests often break because they cannot find an element
any more. This project saves a "fingerprint" of each element a test uses. If an element cannot be found
later, the framework compares the fingerprint with the new page, scores the candidates (similarity score +
a scikit-learn model), repairs the test only when confidence is high, and records every decision.

## Modules (see design/architecture.png)
| File | Module | What it does |
|---|---|---|
| `src/m1_test_execution.py` | M1 | Runs test steps in a browser (Playwright); modes: record, baseline, heal |
| `src/m2_fingerprint_capture.py` | M2 | Saves element fingerprints (D1 = `data/fingerprints.json`) |
| `src/m3_failure_detection.py` | M3 | Detects "element not found" failures |
| `src/m4_healing_engine.py` | M4 | Scores candidate elements (weighted similarity + ML model) |
| `src/m5_decision_review.py` | M5 | auto-heal (>= 0.80), review (0.50-0.79), fail (< 0.50) |
| `src/m6_reporting.py` | M6 | JSON log and HTML report |
| `src/m7_evaluation.py` | M7 | Runs every changed page version with and without healing |
| `src/demo_pages.py`, `src/login_flow.py` | demo | Small login page, 8 versions, and the test |

## Set up (once)
```
python -m venv .venv
.venv\Scripts\activate          (Windows)      source .venv/bin/activate   (Mac/Linux)
pip install -r requirements.txt
python -m playwright install chromium
python -m src.train_model
```

## Run
```
python run_demo.py --headed --pause     guided demo with a visible browser
python run_demo.py                      same demo, terminal only
python -m pytest -q                     13 automated tests
```
Open `reports/healing_report.html` after a run to see the report.

## Honest limits of this first version
- One small demo login page; results are initial, not the final evaluation.
- The model is trained on made-up (synthetic) examples only.
- The "traditional" baseline uses the same tests with fixed locators and no healing. A Selenium
  baseline is planned for the evaluation phase.
- Storage is JSON files. SQLite is planned.
