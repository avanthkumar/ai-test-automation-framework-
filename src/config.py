"""Settings shared by all modules. Values can be changed with environment variables."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEMO_DIR = ROOT / "demo_app"
DATA_DIR = ROOT / "data"
REPORT_DIR = ROOT / "reports"

# Confidence thresholds used by M5 (starting values from the design document).
AUTO_HEAL_THRESHOLD = float(os.getenv("AUTO_HEAL_THRESHOLD", "0.80"))
REVIEW_THRESHOLD = float(os.getenv("REVIEW_THRESHOLD", "0.50"))

# How long a step waits for an element before it counts as "not found".
STEP_TIMEOUT_MS = int(os.getenv("STEP_TIMEOUT_MS", "1500"))

FINGERPRINT_FILE = DATA_DIR / "fingerprints.json"      # D1
RUN_LOG_FILE = REPORT_DIR / "run_log.json"             # D2
REVIEW_QUEUE_FILE = REPORT_DIR / "review_queue.json"  # D2
MODEL_FILE = DATA_DIR / "model.joblib"                 # D2 (trained model)

# Integrated application (API + dashboard + database)
DB_FILE = Path(os.getenv("DB_FILE", str(DATA_DIR / "healing.db")))   # SQLite database (D1 + D2)
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))
UI_DIR = ROOT / "ui"
